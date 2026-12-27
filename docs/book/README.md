# The Nox book

A course in Nox, from the first program to fibers and C headers. Each
chapter builds on the ones before it, explains *why* the language is the
way it is, and ends with exercises. It assumes you have programmed
before, in any language; it doesn't assume C, Zig or Rust, though it
points out where Nox agrees with them and where it doesn't.

Every `nox` block in these chapters is compiled and run by the test suite
(`bin/nox run tests/run.nox -- book`): a block with `test` procedures must pass
them, and an `output` block right after a program must match what it
prints. A block marked as a fragment, or one that shows a compile error,
isn't run. So the code here is current; if a block and the prose disagree,
the block is right and the prose is a bug.

Other shelves: [the tour](../learn/tour.md) is the whole language at a glance, the
same ground in a fifth of the words; the references hold the precise
rules ([language](../reference/language.md), [standard library](../reference/stdlib.md), [tooling](../reference/tooling.md)). The book links to them
where it stops short of the full detail.

## Part I: the basics

1. [Getting started](01-getting-started.md): installing, running,
   testing, and the shape of a Nox file.
2. [Names, values and types](02-names-and-values.md): the `:` rule,
   constants and variables, inference, `undefined`.
3. [Numbers](03-numbers.md): integer and float types, conversions,
   overflow, wrapping, saturating and checked arithmetic.
4. [Control flow](04-control-flow.md): `if`, `while`, `for`, `switch`,
   labels, `with`, `defer`.
5. [Procedures](05-procedures.md): parameters and defaults, `return`,
   methods, procedure pointers, closures that don't escape.

## Part II: data

6. [Arrays, pointers and slices](06-arrays-pointers-slices.md): values
   and addresses, `*`, `[*]`, `*[]`, `mut`, strings.
7. [Structs, unions and tuples](07-structs-and-unions.md): building your
   own types, layouts, tagged unions and `switch` over them.
8. [Optionals and errors](08-optionals-and-errors.md): `?T`, `=>`,
   `orelse`, `Result`, `try`, error return traces, panics.
9. [Memory](09-memory.md): allocators, `defer`, `drop`, what the compiler
   checks about lifetimes and what it doesn't.
10. [Text](10-text.md): `str`, `*str`, `String`, UTF-8, f-strings and
    `Format`.

## Part III: compile time

11. [Compile time](11-compile-time.md): types as values, procedures run
    by the compiler, `compl`, generics with `with`.
12. [Guards and traits](12-guards-and-traits.md): `require`, predicates,
    `T.is`, `T.has`, `T.supports`, traits of your own.
13. [Reflection](13-reflection.md): `x.type`, fields and variants, code
    that writes itself per type.
14. [Modules](14-modules.md): `import`, `export`, `using`, namespaces,
    extending builtin types.

## Part IV: the outside world

15. [The standard library](15-standard-library.md): collections, readers
    and writers, files, processes, the environment.
16. [Concurrency](16-concurrency.md): threads and atomics, then `Stream`:
    `async`, `concur`, `Group`, `select`, cancellation, and the three
    ways of waiting (blocking, a thread pool, an event loop).
17. [C and the machine](17-c-and-the-machine.md): `extern`, C's types,
    importing headers, exporting procedures, layouts, `volatile`,
    assembly.
18. [Building and shipping](18-building.md): build modes, runtime safety,
    targets, warnings, the formatter, tests.

## Conventions in this book

- Examples start with `std := import("std.nox");` and, from chapter 2 on,
  usually `using std.prelude;` (the everyday names: `print`, `println`,
  `Result`, `Error`, `List`, ...) and, in tests, `using std.testing;`
  (`expect`, `expect_equal`, the testing allocator).
- Code that does *not* compile is shown without the `nox` tag, with the
  error the compiler gives.
- "Zig" and "Rust" in asides mean Zig 0.17 and the Rust of 2026, the
  versions Nox was compared against.
