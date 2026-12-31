# 18. Building and shipping

The last chapter is about the tools around the language: how a program
is built for speed or for safety, for this machine or another one; how
it's tested; and how the compiler and formatter keep a codebase tidy.
The [tooling reference](../reference/tooling.md) has every option.

## The commands

```sh
bin/nox run   main.nox            compile and run (program arguments after --)
bin/nox build main.nox -o app     build an executable
bin/nox test  main.nox            run its test... procedures
bin/nox check main.nox            type-check everything, build nothing
bin/nox fmt   main.nox            format in place (--check: only report)
bin/nox c     main.nox -o out.c   the generated C
```

C and assembly files given after the Nox file are compiled and linked in
(`nox build main.nox glue.c start.s`), and `-l NAME` links a C library.

## A project: `build.nox`

Once a project has more than one program, or options you'd rather not type
again, write them in `build.nox`, in the project's folder:

<!-- fragment -->
```nox
programs := .{
    .orbits = .{ .main = "src/main.nox", .out = "build/orbits" },
    .page = .{ .main = "src/page.nox", .target = "wasm32-freestanding", .mode = "small", .out = "build/page.wasm" },
};
```

`nox build` builds them all, `nox build page` one of them, and `nox run
orbits` works from any folder of the project. The file is a list, and
nothing in it is ever run: you can read what a build does.

Some of a program's files are made by another program: a table worked out
from a data file, say. That is a **step**, and its work is written in Nox:

<!-- fragment -->
```nox
steps := .{
    .planets = .{ .run = "tools/planets.nox", .makes = "src/planets.nox" },
};
```

`src/main.nox` imports `planets.nox` like any file. A build runs
`tools/planets.nox` first if `src/planets.nox` isn't there, or if anything
it was made from has changed since: the tool itself, or a file it read. You
don't list those files, since the standard library notes what the tool opens.
Edit `data/planets.csv`, type `nox run orbits`, and you see:

```text
step planets: tools/planets.nox
Mercury: 0.39 au
...
```

`nox step --check` runs every step again and fails if one makes something
else than what is there, which is for continuous integration. The steps of
a package you import never run on your computer. The
[tooling reference](../reference/tooling.md#steps) has the details, and
[its next part](../reference/tooling.md#packages) the packages, which are
named in the same file.

## Build modes

`-O MODE` chooses one of four modes, Zig's:

| Mode | Optimized | Runtime checks | For |
|---|---|---|---|
| `debug` (default) | no | yes | development: fast builds, every check, debug info |
| `safe` | yes | yes | release builds that must not misbehave silently |
| `fast` | yes | no | hot code where every nanosecond counts |
| `small` | for size | no | embedded, small downloads |

The **runtime checks** are the ones met along the book: array bounds,
null unwraps, inactive union variants, integer overflow, division by
zero, oversized shifts, `T.from` that doesn't fit, reaching the end of a
procedure that should have returned. In `debug` and `safe` a failed
check panics with a message and the location (exit code 134). In `fast`
and `small` they're gone, and breaking those rules is *undefined
behaviour*: the optimizer assumes that it never happens.

Inside a hot loop you've proven correct, `builtin.set_runtime_safety(false)`
turns the checks off for the rest of the block, whatever the mode; `true`
turns them back on (in a `fast` build too, around code you don't trust).

The code knows its mode at compile time:

```nox
std := import("std.nox");
builtin := import("builtin");

main := proc() {
    if builtin.mode == .debug or builtin.mode == .safe {
        std.println("checked build");
    } else {
        std.println("unchecked build");
    }
};
```

```output
checked build
```

Only the branch for the mode is compiled. `std.log.debug(...)` uses this
to vanish entirely outside debug builds.

## Targets

`--target ARCH-OS` builds for another machine: `x86_64-linux`,
`x86_64-windows`, `aarch64-linux`, `aarch64-macos`, `riscv64-linux`, ...
(the list is in `grammar/backend.json`). For `x86_64-linux`,
`aarch64-linux`, `x86_64-windows`, `aarch64-macos` and WebAssembly
(`wasm32-wasi`, `wasm32-freestanding`), a program that uses no C needs
nothing else, whatever system you build on. A program that does, and the
other targets, need a C compiler for that target (`--cc NAME`, or found by
convention, like
`x86_64-w64-mingw32-gcc`). `run` and `test` work for
another target when an emulator can run the result: `wine` for Windows,
`qemu-aarch64` and its siblings for Linux on other CPUs.

`builtin.target` describes the target, at compile time: `os` (`.linux`,
`.windows`, `.macos`, ...), `arch`, `endian`, `pointer_bits`. As with
the mode, an `if` on it compiles only the matching branch, which is how
the standard library has one `os.nox` for every system.

## Warnings

The compiler warns about code that's legal but probably wrong:

- a value computed and dropped (`f();` when `f` returns something):
  write `_ = f();` if that's intended;
- a local or an import never used: remove it, or start its name
  with `_`;
- a top-level declaration that the file neither exports nor uses:
  remove it, list it in `export { ... }`, or start its name with `_`;
- a declaration whose value is never read before it's declared again;
- code after a `return`, `break` or `continue`, which can never run;
- an expression statement in a `with T: type` block that isn't a
  `require` (probably a forgotten `require`);
- in a procedure that takes a `Stream`, a call that blocks the thread, a
  lock held while it waits, or `Stream.blocking()` (chapter 16).

There are no knobs to silence one warning or another: each has a way to
write the code that says "I meant it" (for the Stream ones: waiting
through the Stream). `--warnings-as-errors` (`-Werror`)
makes any warning stop the build, which is what continuous integration
should use.

`build`, `run`, `test` and `check` compile every procedure in your own
files, called or not, so a mistake in code nothing calls yet is still
reported.

## The formatter

`nox fmt` writes code in one standard layout, decided by one rule: a
`{ }`, `( )` or `[ ]` whose last item ends with its separator (`;` or
`,`) is written one item per line; without it, on one line.

<!-- fragment -->
```nox
p := Point{ .x = 1, .y = 2 };       // one line
p := Point{
    .x = 1,
    .y = 2,                         // a trailing comma: one per line
};
if done { return }                  // a short block: no `;`
```

So you choose the shape by the trailing separator, and the formatter
does the rest: indentation (four spaces), spacing around operators,
blank lines (at most one in a row). It never changes what the code
means; it refuses to rewrite a file if the syntax tree would change.

## Tests

`nox test file.nox` builds the file in test mode and runs every
top-level procedure named `test...` that takes no parameters:

- a test **fails** when it returns an error (with the error return
  trace, chapter 8) or when it leaves allocations of
  `std.testing.allocator` unfreed (with the leaks listed);
- it's **skipped** when it returns `std.testing.skip("why"&)`;
- `--filter TEXT` runs only the tests whose name contains `TEXT`;
- a panic in a test stops the run, like any panic.

`std.testing` has `expect`, `expect_equal`, `expect_equal_slices`,
`expect_equal_strings`, `expect_error`, the testing allocator, and
`is_test()`, true in a test build. `std.testing.run_out_of_memory(work)`
runs a procedure that takes an allocator again and again, each time with
memory for one allocation more, until there is enough: whichever one
fails, it must return an error that says so, and free what it had taken.

`std.testing.fuzz(target, options)` tests a procedure that takes bytes on
many inputs: `nox test` runs it on its seeds and on the inputs kept in
`testdata/fuzz/`, and `nox test --fuzz=1m` spends a minute making new
ones, guided by the code each input reaches, until one makes it fail
(an error, a leak, a panic). That input is kept, so the next `nox test`
fails on it too, until the bug is fixed.

`nox test --coverage` lists the lines of your files that no test ran,
and `std.testing.bench(target)` with `nox test --bench` reports how long
`target` takes.

## Where to go from here

You've met most of Nox now. Some places to continue:

- [The examples page](../learn/examples.md) reads through the programs in `examples/`, with
  exercises.
- [The language reference](../reference/language.md) is the precise description: when this book and the
  reference disagree, the reference wins.
- [The blogs](https://neperion.github.io/noxlang/blog/index.html) argue for
  the design: why `?` is `unwrap`, why there are no destructors, why the
  byte order is a type.
- `lib/std/` is the standard library's source, readable Nox from top to
  bottom. Reading `list.nox` or `stream/evented.nox` is a good way to see
  how the pieces of this book fit together.

## Exercises

1. Build one of your programs in each mode and compare the sizes of the
   executables and how long they take to run.
2. Write a test that overflows an `i32`, run it in `debug`, then in
   `fast`. What changes, and why is the second result not something to
   rely on?
3. Run `nox fmt --check` on your files from earlier chapters. Then add a
   trailing comma to a struct literal and format again.
