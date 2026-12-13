// node host.mjs host.wasm: loads the program as a page would (nox.js's
// `load`), with imports of its own, and checks its exports.
import { readFileSync } from "node:fs";
import { load } from "../../lib/js/nox.js";
import assert from "node:assert/strict";

const notes = [];
const lines = [];
const program = await load(readFileSync(process.argv[2]), {
    env: {
        scale: (x) => x * 10,
        note: (code) => notes.push(code),
    },
}, { write: (bytes) => lines.push(new TextDecoder().decode(bytes)) });

const exported = WebAssembly.Module.exports(new WebAssembly.Module(readFileSync(process.argv[2])))
    .map((e) => e.name).sort();
assert.deepEqual(exported, ["add", "big", "buffer_address", "buffer_sum", "main", "memory", "scaled"]);
assert.equal(program.exports.add(40, 2), 42);
assert.equal(program.exports.scaled(1.5), 16);
assert.equal(program.exports.big(5), 5_000_000_000_000n);
const address = program.exports.buffer_address() >>> 0;
new Uint8Array(program.memory.buffer, address, 4).set([1, 2, 3, 250]);
assert.equal(program.exports.buffer_sum(4), 256);
assert.equal(program.main(), 5);
assert.deepEqual(notes, [7]);
assert.equal(lines.join(""), "main 5\n");
console.log("ok");
