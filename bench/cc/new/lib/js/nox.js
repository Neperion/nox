// nox.js: loads a Nox program built for wasm32-freestanding, in a page or
// under node. It gives the program what std takes from its host, the
// imports of the module "nox" (lib/std/wasm.nox): the console, the clock
// and random bytes. A page passes its own imports beside them.
//
//   import { load } from "./nox.js";
//   const program = await load(fetch("app.wasm"), { env: { draw(x, y) { ... } } });
//   program.main();                  // runs `main`; returns its exit code
//   await program.runMain();         // the same, allowed to wait
//   program.exports.step(0.016);     // a procedure the program exports
//                                    // (`extern step := proc(dt: f64) { ... }`)
//   await program.suspending.step(0.016);   // the same, allowed to wait
//
// Waiting: a program waits (`s.sleep`, `s.wait_while`, a GPU's answer)
// by suspending, through JavaScript Promise Integration (JSPI: Chrome 137,
// Firefox 153, Safari 27, node 24): `program.suspending.f(...)` calls the
// export `f` so that it may, and gives a promise of its result; the page
// runs meanwhile. One such call runs at a time (the next starts when it
// has finished: the program's stack in its memory holds one call's frames
// at a time). `program.exports.f(...)` calls it plainly, at any time, even
// while a suspending call waits, but then a wait is a panic.
// `program.wake(address, count)`: what the page's own glue calls after
// writing a word the program waits on (`wait_while` in std/stream.nox).
//
// `print` goes to `console.log`, a line at a time (a panic's message too,
// before the program stops with a WebAssembly.RuntimeError).
//
// Under node, `node nox.js app.wasm` runs the program's `main` (allowed to
// wait, where node has JSPI) and exits
// with its code, or 134 when it stops on a panic or a trap (what
// `nox run --target wasm32-freestanding` does).

// JavaScript values held for the program (std.js's `Object`): numbers from
// 1, used again once dropped. The glue `nox build --js` writes keeps the
// page's values here; `options.objects` shares one table between loads.
export class Objects {
    constructor() {
        this.values = [undefined];
        this.free = [];
        this.encoded = null;           // [id, bytes] of the last text asked for
    }
    put(value) {
        const id = this.free.length > 0 ? this.free.pop() : this.values.length;
        this.values[id] = value;
        return id;
    }
    get(id) {
        return this.values[id >>> 0];
    }
    drop(id) {
        id >>>= 0;
        if (id !== 0 && id < this.values.length) {
            this.values[id] = undefined;
            this.free.push(id);
            if (this.encoded?.[0] === id) this.encoded = null;
        }
    }
    // String(value) in UTF-8 (kept for the copy that follows)
    text(id) {
        id >>>= 0;
        if (this.encoded?.[0] !== id) this.encoded = [id, new TextEncoder().encode(String(this.values[id]))];
        return this.encoded[1];
    }
}

// An import that waits: `f` returns a promise, and the program waits for
// it (JSPI) inside a call made through `program.suspending`
// (`extern "m" f: proc.suspending(...)`).
const SUSPENDING = Symbol("nox.suspending");
export function suspending(f) {
    return { [SUSPENDING]: f };
}

// `source`: the program's bytes (an ArrayBuffer or a typed array), a
// `WebAssembly.Module`, or a `Response` (or the promise of one, as `fetch`
// gives). `imports`: the program's imports, by module (`{ env: { ... } }`).
// `options.write(bytes)`: where the console's bytes go instead.
// `options.objects`: the table of JavaScript values (`Objects`) to use.
export async function load(source, imports = {}, options = {}) {
    let memory = null;
    const objects = options.objects ?? new Objects();
    const decoder = new TextDecoder();
    let line = "";
    const write = options.write ?? ((bytes) => {
        line += decoder.decode(bytes, { stream: true });
        let end;
        while ((end = line.indexOf("\n")) >= 0) {
            console.log(line.slice(0, end));
            line = line.slice(end + 1);
        }
    });
    const flush = () => {
        if (line.length > 0) {
            console.log(line);
            line = "";
        }
    };
    // wasm32 addresses and lengths arrive as signed 32-bit numbers
    const bytes = (address, length) => new Uint8Array(memory.buffer, address >>> 0, length >>> 0);
    const jspi = typeof WebAssembly.Suspending === "function" && typeof WebAssembly.promising === "function";
    // whether the program runs now inside a suspending call (and may wait)
    let suspendable = false;
    // those waiting, by the address of their word: [resolve]
    const waiters = new Map();
    const wake = (address, count = 1) => {
        address >>>= 0;
        const list = waiters.get(address);
        if (!list) return 0;
        const woken = list.splice(0, Math.max(0, count >>> 0));
        if (list.length === 0) waiters.delete(address);
        for (const resolve of woken) resolve();
        return woken.length;
    };
    // waits while the u32 at `address` is `expected`, at most `ms` (< 0: no
    // limit); address 0: just the time
    const wait = (address, expected, ms) => {
        address >>>= 0;
        if (address !== 0 && new Uint32Array(memory.buffer, address, 1)[0] !== (expected >>> 0)) {
            return 1;                    // changed already: no need to suspend
        }
        return new Promise((resolve) => {
            let timer = null;
            const done = () => {
                if (timer !== null) clearTimeout(timer);
                resolve();
            };
            if (address !== 0) {
                const list = waiters.get(address) ?? [];
                list.push(done);
                waiters.set(address, list);
            }
            if (ms >= 0) {
                timer = setTimeout(() => {
                    const list = waiters.get(address);
                    const i = list ? list.indexOf(done) : -1;
                    if (i >= 0) list.splice(i, 1);
                    if (list && list.length === 0) waiters.delete(address);
                    done();
                }, ms);
            }
        }).then(() => {
            suspendable = true;          // the suspending call goes on
            return 0;
        });
    };
    const nox = {
        write(address, length) {
            write(bytes(address, length));
        },
        clock(real) {
            return real ? Date.now() : performance.now();
        },
        random(address, length) {
            const all = bytes(address, length);
            for (let i = 0; i < all.length; i += 65536) {      // at most 64 KiB a call
                crypto.getRandomValues(all.subarray(i, i + 65536));
            }
        },
        can_suspend() {
            return jspi && suspendable ? 1 : 0;
        },
        wait: jspi ? new WebAssembly.Suspending(wait) : () => {
            throw new Error("nox.js: this JavaScript engine can't suspend WebAssembly (no JSPI)");
        },
        wake(address, count) {
            wake(address, count);
        },
        drop_object(id) {
            objects.drop(id);
        },
        text_length(id) {
            return objects.text(id).length;
        },
        text_copy(id, address, length) {
            bytes(address, length).set(objects.text(id).subarray(0, length >>> 0));
        },
    };
    // `suspending(f)`: f's promise waited for, from a suspending call only
    const given = {};
    for (const [module, functions] of Object.entries({ ...imports, nox: { ...nox, ...imports.nox } })) {
        given[module] = { ...functions };
        for (const [name, value] of Object.entries(functions)) {
            const f = value?.[SUSPENDING];
            if (typeof f !== "function") continue;
            given[module][name] = jspi ? new WebAssembly.Suspending((...args) => {
                if (!suspendable) throw new Error(`nox.js: ${module}.${name} waits, so it must be called inside an export called through program.suspending`);
                return Promise.resolve(f(...args)).then((result) => {
                    suspendable = true;      // the suspending call goes on
                    return result;
                });
            }) : () => {
                throw new Error(`nox.js: ${module}.${name} waits, and this JavaScript engine can't suspend WebAssembly (no JSPI)`);
            };
        }
    }
    const instance = await instantiate(await source, given);
    memory = instance.exports.memory;
    // each export twice: called plainly, or allowed to wait (one at a time)
    const exports = {};
    const suspending = {};
    let last = Promise.resolve();
    for (const [name, value] of Object.entries(instance.exports)) {
        if (typeof value !== "function") {
            exports[name] = value;
            continue;
        }
        exports[name] = (...args) => {
            const before = suspendable;
            suspendable = false;
            try {
                return value(...args);
            } finally {
                suspendable = before;
            }
        };
        const promising = jspi ? WebAssembly.promising(value) : null;
        suspending[name] = (...args) => {
            const run = () => {
                if (!promising) return exports[name](...args);
                const before = suspendable;
                suspendable = true;
                try {
                    return promising(...args);
                } finally {
                    suspendable = before;
                }
            };
            const result = last.then(run);
            last = result.then(() => {}, () => {});
            return result;
        };
    }
    return {
        instance,
        exports,
        suspending,
        memory,
        wake,
        objects,
        // Runs the program's `main` and returns its exit code.
        main() {
            try {
                return exports.main();
            } finally {
                flush();
            }
        },
        // The same through `suspending` (allowed to wait): a promise of
        // the exit code.
        async runMain() {
            try {
                return await suspending.main();
            } finally {
                flush();
            }
        },
    };
}

async function instantiate(source, imports) {
    if (source instanceof WebAssembly.Module) {
        return WebAssembly.instantiate(source, imports);
    }
    if (typeof Response !== "undefined" && source instanceof Response) {
        if (WebAssembly.instantiateStreaming && source.headers.get("Content-Type") === "application/wasm") {
            return (await WebAssembly.instantiateStreaming(source, imports)).instance;
        }
        source = await source.arrayBuffer();
    }
    return (await WebAssembly.instantiate(source, imports)).instance;
}

// node nox.js app.wasm: runs it
if (typeof process !== "undefined" && process.argv?.length > 1) {
    const { pathToFileURL } = await import("node:url");
    if (import.meta.url === pathToFileURL(process.argv[1]).href) {
        const fs = await import("node:fs");
        if (process.argv.length < 3) {
            process.stderr.write("usage: node nox.js PROGRAM.wasm\n");
            process.exit(2);
        }
        const program = await load(fs.readFileSync(process.argv[2]), {}, { write: (bytes) => fs.writeSync(1, bytes) });
        try {
            process.exitCode = await program.runMain();
        } catch (e) {
            if (!(e instanceof WebAssembly.RuntimeError)) {
                throw e;
            }
            // a panic (its message is printed) or a trap, where the
            // program can't go on: a stack overflow, a failed check
            // built to trap (`options.checks = .trap`)
            process.stderr.write(`error: the program stopped: ${e.message}\n`);
            process.exitCode = 134;
        }
    }
}
