// node chosen.mjs chosen.wasm: the page's `frame` is there, and counts on.
import { readFileSync } from "node:fs";
import { load } from "../../lib/js/nox.js";
import assert from "node:assert/strict";

const program = await load(readFileSync(process.argv[2]));
program.main();
assert.equal(program.exports.frame(), 56);
assert.equal(program.exports.frame(), 57);
console.log("ok");
