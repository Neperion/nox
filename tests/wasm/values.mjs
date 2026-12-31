// node values.mjs values.wasm: the imports and exports of values.nox by C's
// calling convention for WebAssembly: a struct of one number is that
// number, a vector its items, any other struct the address of it; one that
// isn't a single number is given back at the address that comes first.
import { readFileSync } from "node:fs";
import { load } from "../../lib/js/nox.js";
import assert from "node:assert/strict";

const lines = [];
const f32 = (at, n) => new Float32Array(program.memory.buffer, at >>> 0, n);
const text = (at) => {
    const [address, length] = new Uint32Array(program.memory.buffer, at >>> 0, 2);
    return new TextDecoder().decode(new Uint8Array(program.memory.buffer, address, length));
};
const program = await load(readFileSync(process.argv[2]), {
    env: {
        moved: (to, p, by) => {
            const [x, y] = f32(p, 2);
            f32(to, 2).set([x + by, y - by]);
        },
        halved: (x) => x / 2,
        bigger: (x) => x + 1,                   // (256 for 255: only its low byte counts)
        total: (a, b) => a * 10 + b,
        long: (t) => text(t).length > 3,
    },
}, { write: (bytes) => lines.push(new TextDecoder().decode(bytes)) });
const e = program.exports;

assert.equal(e.sum2(1.5, 2), 3.5);
assert.equal(e.second(1, 7), 7);
assert.equal(e.next(41), 42);
assert.equal(e.below(-5), -6);
assert.equal(e.top(65535), 0);
for (const x of [0, -0, 0.5, -0.5, 1.5, 2.5, -2.5, 7.25, -7.75, 8388607.5, 1e300, -Infinity, NaN]) {
    const even = x % 1 === 0 || x !== x || !isFinite(x) ? x : Math.abs(x % 2) === 0.5 ? Math.trunc(x) : Math.abs(x % 1) === 0.5 ? Math.trunc(x) + Math.sign(x) : Math.round(x);
    const want = [Math.floor(x), Math.ceil(x), Math.trunc(x), even];
    for (let way = 0; way < 4; way++) {
        assert.ok(e.whole(x, way) === want[way] || x !== x && e.whole(x, way) !== e.whole(x, way), `${x} ${way}`);
        assert.ok(Object.is(e.whole(x, way + 4), Math.fround(want[way])), `${x} f32 ${way}`);
    }
}
assert.equal(e.flipped(0), 1);
assert.equal(e.flipped(1), 0);

const room = e.room_address() >>> 0;
e.twice(room, 1, 2, 3, 4.5);
assert.deepEqual([...f32(room, 4)], [2, 4, 6, 9]);
f32(room, 2).set([10, 20]);
e.away(room + 16, room);
assert.deepEqual([...f32(room + 16, 2)], [13, 17]);
new Uint8Array(program.memory.buffer, room, 4).set([104, 105, 106, 107]);
new Uint32Array(program.memory.buffer, room + 8, 2).set([room, 4]);
e.tail(room + 16, room + 8);
assert.equal(text(room + 16), "ijk");
e.half(room, -7n, -1n);                         // (its low half, then its high one)
assert.deepEqual([...new BigInt64Array(program.memory.buffer, room, 2)], [-3n, -1n]);

assert.equal(e.go(), 0);
program.main();
assert.equal(lines.join(""), `moved 5.5 -6.0, halved 3.5, bigger 0, total 12.5
long true false
left|:right true
100 107 43 100 -105 1234 bad at 2 0 
7.0 -901.5 -300 5
of procedures 246
1648 901234567890123456789 false
40 true true true 59
5 7390 8000 true 127 32767
`);

// The types of the module's procedures. V8 has an i32 given back after two
// other integers on its stack, and may read 8 bytes there where it wrote 4
// (seen with node 22): such a number is an i64 (compiler/opt_wasm.nox).
const bytes = readFileSync(process.argv[2]);
let at = 8;
const number = () => {
    let n = 0;
    for (let up = 0; ; up += 7) {
        const b = bytes[at++];
        n |= (b & 0x7f) << up;
        if (b < 0x80) return n >>> 0;
    }
};
const [I32, I64] = [0x7f, 0x7e];
let several = 0;
while (at < bytes.length) {
    const id = bytes[at++];
    const size = number();
    const end = at + size;
    if (id === 1) {
        for (let left = number(); left > 0; left--) {
            assert.equal(bytes[at++], 0x60);
            const takes = number();
            at += takes;
            const count = number();
            const gives = [...bytes.subarray(at, at + count)];
            at += count;
            several += count > 2;
            const integers = gives.filter((t) => t === I32 || t === I64);
            assert.ok(!integers.slice(2).includes(I32), `a procedure gives ${gives}`);
        }
    }
    at = end;
}
console.log(`ok, ${several} types with more than two results`);
