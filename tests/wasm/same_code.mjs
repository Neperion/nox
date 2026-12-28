// node same_code.mjs same_code.wasm: what same_code.nox writes
// (same_code.out), and that a module made by Nox without debug information
// has no two procedures with the same code but those whose address is
// taken.
import { readFileSync } from "node:fs";
import { load } from "../../lib/js/nox.js";
import assert from "node:assert/strict";

const path = process.argv[2];
const module = readFileSync(path);
const pieces = [];
const program = await load(module, {}, { write: (bytes) => pieces.push(Buffer.from(bytes)) });
assert.equal(program.main(), 0);
assert.equal(Buffer.concat(pieces).toString(), readFileSync(new URL("same_code.out", import.meta.url), "utf8"));

if (/(safe|small|fast)-native/.test(path)) {
    let at = 8;
    const number = () => {
        for (let n = 0, shift = 0; ; shift += 7) {
            const byte = module[at++];
            n += (byte & 0x7f) * 2 ** shift;
            if (byte < 0x80) return n;
        }
    };
    const seen = new Map();
    while (at < module.length) {
        const kind = module[at++];
        const end = number() + at;
        if (kind === 10) {
            for (let left = number(); left > 0; left--) {
                const size = number();
                const code = module.toString("hex", at, at += size);
                seen.set(code, (seen.get(code) ?? 0) + 1);
            }
        }
        at = end;
    }
    assert.ok(seen.size > 10);
    // (`one_more` and `next_one`)
    assert.deepEqual([...seen.values()].filter((n) => n > 1), [2]);
}
