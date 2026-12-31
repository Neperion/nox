# Nox documentation

Four shelves, kept apart on purpose: what's *true* (reference), how to
*learn* it (the book and learn), how it *compares* (compare), and opinions about it
(blog). For toying with your own programs, there's the playground.

## Reference: the technical truth

Precise, complete, no persuasion. When the docs disagree, these win.

| Page | Contents |
|---|---|
| [Language reference](reference/language.md) | the language: syntax, types, expressions, compile time, guards, modules, runtime safety, builtins |
| [Guide to the standard library](reference/stdlib.md) | the standard library, subject by subject; [name by name](https://neperion.github.io/noxlang/std/index.html) |
| [Tooling reference](reference/tooling.md) | `nox` commands, build modes and targets, tests, formatter, warnings, editors |
| [What a Nox library promises](reference/libraries.md) | the quality bar of `std` and the libraries, and the tool that checks it |
| [Compiler internals](reference/internals.md) | how the compiler is organized, and how to extend it |
| [Roadmap](reference/roadmap.md) | what's planned, what's waiting, what's been decided against |
| [How Nox got here](reference/history.md) | the port from Python, self-hosting, and the machine code, step by step |
| [Friction log](reference/friction.md) | what writing the compiler in Nox showed about the language |

## Learn: the book, the tour, the examples

Every `nox` block on these pages is compiled and run by the test suite.

| Page | Contents |
|---|---|
| [The book](book/README.md) | **The Nox book**: 18 chapters from the first program to fibers and C headers, with the reasons behind each feature and exercises. Start here. |
| [The guided tour](https://neperion.github.io/noxlang/tour/index.html) | short lessons with exercises, run in the browser |
| [What to use for what](learn/what-to-use.md) | which part of Nox does which job, when threads, an event loop or the graphics card pay off, and habits to leave behind: read it before starting a program, or give it to the AI model that writes one |
| [Nox by example](learn/tour.md) | the whole language through small, complete programs: the book's ground in a fifth of the words |
| [More than a hundred everyday tasks](learn/everyday.md) | text, files, dates, JSON, the web: how each is done, ready to copy |
| [The examples](learn/examples.md) | a guided reading of the programs in `examples/`, with exercises |
| [A Windows program](learn/windows.md) | from setup to an `.exe` without a console that runs on another PC, and what it needs there |
| [Bytes to text](learn/bytes-to-text.md) | moving code to `str` as UTF-8 text: what to do with each kind of data, by where it comes from |

## Compare: Nox and other languages

| Page | Contents |
|---|---|
| [Nox and Zig](compare/zig.md) | the Zig language reference, feature by feature: same, different, missing |
| [Design decisions](compare/decisions.md) | Nox's design decisions in one list, and what they differ from |
| [Performance](compare/performance.md) | zero cost and safety against C, C++, Rust and Zig: layouts, generated code, checks, and what falls short |

## Blogs: informal and opinionated

[The blogs](https://neperion.github.io/noxlang/blog/index.html) live on the website
(their sources are in the website's repository, noxlang). *Counterpoint*
argues Nox's design against posts from neighbouring languages, *Design
notes* presents what sets Nox apart, each with its weaknesses, and the
other columns compare, measure and teach. Opinions, with sources; the
website's build compiles and runs their code.

## Playground: try things

The playground on the website runs the compiler in your browser, and the
programs it makes: it checks a program as you type, runs it, formats it
and shows its C. Every complete example of the tour, the book and the
blogs runs there from the ▶ button at its top right. In the repository, [playground/](../playground/README.md) has
runnable starters with suggestions to break them, and `play.nox`, which
reruns your program every time you save it.
