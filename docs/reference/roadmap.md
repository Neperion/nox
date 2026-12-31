# Roadmap

What is planned for Nox, what waits for a reason to be built, and what was
decided against. How it came to be what it is today is in
[How Nox got here](history.md).

Nox is at development builds: the language and the library change from one
to the next, and nothing here has a date.

## Where it is going

- A general-purpose low-level language that works freestanding (no OS,
  no C library) and is a fully fledged systems language on top of an OS.
- Machine code of its own on the common targets, with C kept for every
  other one.
- Memory and IO after Zig's model: explicit allocators, runtime safety
  checks, `std.Stream` for everything that waits. Whatever the
  documentation calls an error and the compiler can detect is a compile
  error.
- Compile time stays as it is: types come from procedures returning
  `type`, reflection and constraints.
- Platforms: Linux, macOS and the BSDs, Windows, and WebAssembly.

## Planned

**A first release.** Packages for Linux, macOS and Windows are built and
tested by a workflow ([dist/README.md](../../dist/README.md)). The release
waits for the work on the compiler to settle.

**Less left to C.** Programs that use no C are built with no C compiler for
Linux on x86-64 and AArch64, Windows on x86-64, macOS on Apple silicon and
WebAssembly. What is left:

- Windows programs that call the system directly instead of the C library,
  as Linux programs do (macOS and OpenBSD keep theirs, which is their
  system's interface);
- the instruction sets of `--cpu` in Nox's own machine code (C makes them
  today; procedures that take a proof from `std.cpu` have AVX2's and
  AVX-512's), and WebAssembly's vectors;
- loops that read a number only in some of their turns, on vectors (`x if
  k & 4 != 0 else y` with `x` and `y` from slices), as AVX2's masks allow;
- debug information for programs on macOS.

**C libraries as packages.** `build.nox` names a project's packages, its
programs and the steps that make some of its files. A C library whose
sources are built with the program, as `zig cc` does for Zig's packages, has
no such entry yet: its files are named one by one.

**The terminal on macOS and FreeBSD.** `std.term` runs on Linux and Windows.

## Open designs

These have a direction and no final shape.

- **Types with a promise.** A type of your own that says which values it
  never holds (Ada's range subtypes, Rust's pattern types
  `u32 is 1..`), so that `null` can use them: `NonZero`, `NonMax` and
  `NonNan` would then be library code. With it, distinct types: an existing
  type's representation under a new name with methods of its own, as
  Odin's `distinct`, which would do the same for `Ended`. The aim is one
  design from which both, and the conversions they allow, follow: a new
  type is a representation plus a promise, and it converts to its base by
  itself when every value is one, and from it by `X.from`, checked.
- **What the compiler knows and Nox code could do.** `Vec`'s `sum` and
  `Ended`'s `len` are library code already. The rest of the compiler's
  special cases are to be looked at the same way, and so are the features
  whose form came from compiling to C.

## Waiting for a need

- **Arrays and slices with a sentinel** (`[N]T` and `*[]T` ending with a
  value): only the pointer, `Ended(T, s)`, exists.
- **Guaranteed tail calls.** Where C builds the program they need Clang 13
  or GCC 15.
- **More than about 32,000 fibers at once on Linux.** Each stack and its
  guard page take two of the mappings a process may have
  (`vm.max_map_count` raises the limit). More would need stacks without a
  guard page and a stack check in the code.

## Decided against

- **In the syntax:** multiline strings, doc comments apart from ordinary
  ones, variadic Nox procedures, a `switch` expression, values of blocks and
  loops (`break @blk value`, a loop's `else`).
- **Hidden work:** operator overloading, implicit dereferencing or
  address-taking, `==` on slices, a `format` method that `f"{x}"` calls on
  its own (`f"{x&.fmt()}"` asks for it), a `for` that calls a type's
  `next` (`while it mut&.next()? => x: { }` shows the call), defaults that
  run a procedure in the program.
- **Operators:** wrapping or saturating ones (they are procedures with a
  name), operator methods on `bool`.
- **In the type system:** immutable locals, packed unions (a bitcast between
  packed structs does the same), building types from descriptions (Zig's
  `@Type`) for now.
- **At run time:** escaping closures, `comptime var` in runtime code.
- **Safety:** `unsafe` blocks and other marks in the source (`nox audit`
  lists the places instead), a debug mode that checks generations of
  memory.

The reasons are in the [design decisions](../compare/decisions.md) and, at
more length, in [Counterpoint](https://neperion.github.io/noxlang/blog/counterpoint/index.html).
