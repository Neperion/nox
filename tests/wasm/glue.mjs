// node glue.mjs glue.wasm glue.js: loads glue.nox through the glue its
// build wrote, with the page's functions in JavaScript's values.
import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";
import assert from "node:assert/strict";

const { load } = await import(pathToFileURL(process.argv[3]).href);  // (a URL: on Windows a path starts c:)
const logged = [];
const page = {
    greet: (name) => ({ hello: name }),
    find: (name) => name === "body" ? { tag: "body", n: 7 } : null,
    sum: (xs) => { assert.ok(xs instanceof Float32Array); return xs.reduce((a, b) => a + b, 0); },
    bytes_len: (b) => { assert.ok(b instanceof Uint8Array, `${Object.prototype.toString.call(b)} ${b?.constructor?.name} ${b?.length}`); return b.length; },
    length_of: (p) => Math.hypot(p.x, p.y),
    info: (o) => ({ count: o.n, ok: true, where: { x: 1, y: 2 } }),
    maybe: (n) => n > 0 ? n + 10 : null,
    big: (n) => { assert.equal(typeof n, "bigint"); return -n; },
    flag: (b) => { assert.equal(typeof b, "boolean"); return !b; },
    log: (o) => logged.push(o),
    later: async (n) => n * 2,
    describe: (layouts, objects) => {
        assert.deepEqual(layouts, [
            { stride: 20n, attributes: [{ format: 1, offset: 0n, location: 0 }, { format: 2, offset: 12n, location: 1 }], label: "mesh" },
            { stride: 4n, attributes: [{ format: 3, offset: 0n, location: 2 }], step: 1 },
        ]);
        assert.ok(!("label" in layouts[1]) && !("step" in layouts[0]));
        assert.deepEqual(objects, [{ hello: "Otus" }, { tag: "body", n: 7 }]);
        return layouts.length + objects.length - 1;
    },
    pipeline: (p) => {
        assert.deepEqual(p, {
            topology: "triangle-list",
            entries: [{ binding: 0, resource: { buffer: { hello: "Otus" }, offset: 256 } }, { binding: 1, resource: { tag: "body", n: 7 } }],
            source: "@vertex",
            fallback: "empty",
        });
        return 4;
    },
    topology: (n) => ["point-list", "triangle-list"][n],
};
const program = await load(readFileSync(process.argv[2]), { page });
assert.equal(program.exports.run("Otus"), 100);
assert.deepEqual(logged, [{ hello: "Otus" }]);
const o = { k: 1 };
assert.equal(program.exports.pass_back(o, true), o);
// a suspending import: without JSPI (node before 24) an error that says so
if (typeof WebAssembly.Suspending !== "function") {
    assert.throws(() => program.exports.wait_add(3), /can't suspend WebAssembly/);
} else {
    assert.equal(await program.suspending.wait_add(3), 7);
}
// a function missing from those given
await assert.rejects(load(readFileSync(process.argv[2]), { page: { ...page, sum: undefined } }), /no page\.sum/);
console.log("ok");
