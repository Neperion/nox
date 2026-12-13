// node waits.mjs waits.wasm: runs waits.nox's exports as a page would.
import { readFileSync } from "node:fs";
import { load } from "../../lib/js/nox.js";
import assert from "node:assert/strict";

if (typeof WebAssembly.Suspending !== "function") {
    console.log("skipped: this node has no JSPI (node 24 has)");
    process.exit(0);
}
const lines = [];
let program = null;
let peeked = null;
program = await load(readFileSync(process.argv[2]), {
    env: {
        set_later(address, value, ms) {
            setTimeout(() => {
                peeked = program.exports.peek();          // plain, while `run` waits
                new Uint32Array(program.memory.buffer, address >>> 0, 1)[0] = value;
                program.wake(address);
            }, ms);
        },
    },
}, { write: (bytes) => lines.push(new TextDecoder().decode(bytes)) });

let ticks = 0;
const ticker = setInterval(() => ticks++, 5);
assert.equal(await program.suspending.run(), 7);
clearInterval(ticker);
assert.equal(peeked, 0);
assert.ok(ticks >= 5, `the host ran while the program waited (${ticks} ticks)`);
// two at once: the second starts when the first has finished
const both = await Promise.all([program.suspending.run(), program.suspending.run()]);
assert.deepEqual(both, [7, 7]);
assert.throws(() => program.exports.wait_plainly(), WebAssembly.RuntimeError);
assert.match(lines.join(""), /can't wait here/);
console.log("ok");
