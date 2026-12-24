// node lines.mjs lines.wasm: runs the program, whose `stop` throws, and
// looks up the addresses of the error's call stack in the module's debug
// information (DWARF's line numbers).
import { readFileSync } from "node:fs";
import { load } from "../../lib/js/nox.js";
import assert from "node:assert/strict";

const bytes = readFileSync(process.argv[2]);

let at = 0;
const uleb = () => {
    let value = 0, shift = 1, b;
    do {
        b = bytes[at++];
        value += (b & 0x7f) * shift;
        shift *= 128;
    } while (b >= 0x80);
    return value;
};
const sleb = () => {
    let value = 0, shift = 1, b;
    do {
        b = bytes[at++];
        value += (b & 0x7f) * shift;
        shift *= 128;
    } while (b >= 0x80);
    return b & 0x40 ? value - shift : value;
};

// The module's sections: where the code starts (what DWARF's addresses
// count from), and the custom ones by name.
let code = 0;
const custom = new Map();
at = 8;
while (at < bytes.length) {
    const id = bytes[at++];
    const size = uleb();
    const end = at + size;
    if (id === 10) {
        code = at;
    } else if (id === 0) {
        const len = uleb();
        const name = bytes.toString("utf8", at, at + len);
        custom.set(name, [at + len, end]);
    }
    at = end;
}
if (!/debug[^/\\]*$/.test(process.argv[2])) {
    process.exit(0);                    // (only a debug build has any: debug-native.wasm)
}
for (const name of ["name", ".debug_info", ".debug_abbrev", ".debug_line"]) {
    assert(custom.has(name), `no section ${name}`);
}

// Every row of .debug_line: [address, line], in the order of its sequences.
const rows = [];
const [start, end] = custom.get(".debug_line");
at = start;
while (at < end) {
    const next = at + 4 + bytes.readUInt32LE(at);
    const version = bytes.readUInt16LE(at + 4);
    at += version >= 5 ? 8 : 6;          // (5: with the size of an address, and of a segment's number)
    let program = at + 4 + bytes.readUInt32LE(at);
    at += 4;
    const least = bytes[at];
    const base = bytes.readInt8(at + 3);
    const range = bytes[at + 4];
    const first = bytes[at + 5];
    const operands = [...bytes.subarray(at + 6, at + 5 + first)];
    at = program;
    let address = 0, line = 1;
    while (at < next) {
        const op = bytes[at++];
        if (op >= first) {
            address += Math.floor((op - first) / range) * least;
            line += base + (op - first) % range;
            rows.push([address, line]);
        } else if (op === 0) {
            const size = uleb();
            const after = at + size;
            const what = bytes[at];
            if (what === 1) {
                rows.push([address, 0]);  // (the end of a sequence)
                address = 0;
                line = 1;
            } else if (what === 2) {
                address = bytes.readUInt32LE(at + 1);
            }
            at = after;
        } else if (op === 1) {
            rows.push([address, line]);
        } else if (op === 2) {
            address += uleb() * least;
        } else if (op === 3) {
            line += sleb();
        } else if (op === 8) {
            address += Math.floor((255 - first) / range) * least;
        } else if (op === 9) {
            address += bytes.readUInt16LE(at);
            at += 2;
        } else {
            for (let n = 0; n < operands[op - 1]; n++) {
                uleb();
            }
        }
    }
    at = next;
}

const line_of = (address) => {
    for (let k = 0; k + 1 < rows.length; k++) {
        if (rows[k][1] !== 0 && rows[k][0] <= address && address < rows[k + 1][0]) {
            return rows[k][1];
        }
    }
    return 0;
};

let stack = "";
const program = await load(bytes, {
    env: {
        stop: () => {
            stack = new Error("stopped").stack;
        },
    },
}, { write: () => {} });
assert.equal(program.main(), 0);

const lines = [];
for (const [, name, , offset] of stack.matchAll(/at (\S+) \((wasm:\S+):0x([0-9a-f]+)\)/g)) {
    for (const wanted of ["deeper", "deep", "main"]) {
        if (name.split(/[^a-z]+/).at(-1) === wanted) {
            lines.push(`${wanted} ${line_of(parseInt(offset, 16) - code)}`);
        }
    }
}
assert.deepEqual(lines.slice(0, 3), ["deeper 11", "deep 18", "main 23"], stack);
console.log("ok");
