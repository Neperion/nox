<h1 align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset=".github/logo/nox-wordmark-on-dark.svg">
    <img src=".github/logo/nox-wordmark-on-light.svg" alt="Nox" width="185">
  </picture>
</h1>

<p align="center">
  <a href="https://neperion.github.io/noxlang/"><b>Website</b></a> ·
  <a href="https://neperion.github.io/noxlang/tour/index.html">Tour</a> ·
  <a href="https://neperion.github.io/noxlang/book/index.html">Book</a> ·
  <a href="https://neperion.github.io/noxlang/play.html">Playground</a> ·
  <a href="https://neperion.github.io/noxlang/blog/index.html">Blogs</a>
</p>

Nox is a low-level programming language for the places C goes: operating
systems, microcontrollers, games, tools, and libraries other languages call.
On common systems, debug and optimized builds go straight to machine code;
everything else compiles through C, so Nox runs wherever a C compiler does.
Its compiler is written in Nox.

```nox
std := import("std.nox");

Point := struct { x: i32, y: i32 = 0 };

Point.len2 := proc(self: Self) -> i32 {
    return self.x * self.x + self.y * self.y;
};

main := proc() {
    p := Point{ .x = 3, .y = 4 };
    std.println(f"{p} has squared length {p.len2()}");
};
```

**Status: development builds.** Nox is usable and tested (the compiler builds
itself), but the language and the library still change from one build to the
next (`0.1.0-dev.1`, ...), with no promise that code keeps working.
[CHANGELOG.md](CHANGELOG.md) lists what changed.

## What it's like

- **Compile-time code instead of extra syntax.** Generics, reflection and
  type functions are ordinary Nox run by the compiler.
- **Safety you can see and choose.** Four build modes (`debug`, `safe`,
  `fast`, `small`); `nox audit` lists the operations the compiler can't check.
- **No hidden allocation.** Allocators are values you pass; f-strings format
  without allocating.
- **Async without two kinds of functions.** Whether code blocks or yields is
  a parameter, so one function serves both.
- **C without bindings.** Import a C header and call it.
- **Small targets.** Bare-metal Cortex-M, no libc, worst-case stack use from
  `nox stack`.

## Install

There is no packaged release yet, so you build Nox from source. That takes
a C compiler (gcc or clang; on macOS `xcode-select --install`) and about
half a minute:

```
sh bootstrap/build.sh            # builds bin/nox from the C seed for your system
bin/nox run examples/hello.nox
```

On Windows, install [MSYS2](https://www.msys2.org/), run
`pacman -S mingw-w64-ucrt-x86_64-gcc`, and put `C:\msys64\ucrt64\bin` on your
`PATH`; then `bootstrap\build.cmd` does the same from a Command Prompt.
`bootstrap/README.md` explains the seeds, and how other systems get a first
compiler.

[A Windows program, from setup to release](docs/learn/windows.md) goes on
from there to a window of your own.

`bin/nox install` then installs that compiler for your user
(`%LOCALAPPDATA%\Programs\Nox` on Windows, `~/.local/share/nox`
elsewhere), and puts it on your `PATH`, so your projects and editor use it
while `bin/nox` stays the one you work on. A project's `build.nox` can say
which Nox it needs: `nox_version := "0.1.0-dev.2";`.

Nox still needs a C compiler for what is C in a program (a header, a `.c`
file) and to build for most other systems. A program that uses no C is
built without one for Linux and Windows on x86-64 and for WebAssembly, on
any system.

## Using it

```
nox init  hello               start a program in a new folder
nox run   file.nox            compile and run (program arguments after --)
nox build file.nox -o app     build an executable (-O debug|safe|fast|small)
nox build                     build every program that build.nox names
nox test  file.nox            run its test procedures
nox check file.nox            type-check without building
nox fmt   file.nox            format in place
nox c     file.nox -o out.c   write it as C
```

`--target ARCH-OS` cross-compiles (`x86_64-windows`, `aarch64-linux`,
`wasm32-wasi`, `arm-freestanding`, ...).

## Learn

- [The Nox book](docs/book/README.md): 18 chapters, from the first program to
  fibers and C headers.
- [The guided tour](https://neperion.github.io/noxlang/tour/index.html): short lessons
  with exercises, in the browser.
- [Nox by example](docs/learn/tour.md): the whole language in small programs.
- [More than a hundred everyday tasks](docs/learn/everyday.md): how each is
  done, ready to copy.
- [What to use for what](docs/learn/what-to-use.md): which part of the library
  does which job, and when to use threads, an event loop or the graphics card.
  If an AI model writes your Nox, have it read this page first.
- [Language reference](docs/reference/language.md),
  [standard library](docs/reference/stdlib.md),
  [tools](docs/reference/tooling.md),
  [safety catalogue](docs/reference/safety.md).
- The website, with a playground: https://neperion.github.io/noxlang/

The test suite compiles and runs the examples of the book and the tour.

## Editors

The compiler includes a language server (`nox lsp`). VS Code support is in
[editors/vscode](editors/vscode), Kate in [editors/kate](editors/kate), and
Neovim, Helix and Zed setup in [docs/reference/tooling.md](docs/reference/tooling.md);
the tree-sitter grammar is [tree-sitter-nox](https://github.com/Neperion/tree-sitter-nox).

## Related repositories

- [noxlang](https://github.com/Neperion/noxlang): the website, its blogs
  and the playground.
- [tree-sitter-nox](https://github.com/Neperion/tree-sitter-nox): the
  tree-sitter grammar.
- [noxc](https://github.com/Neperion/noxc): the
  first compiler, in Python, archived (its history; nothing builds with it).

## Contributing

Bug reports, especially miscompilations, are the most useful thing you can
send. See [CONTRIBUTING.md](CONTRIBUTING.md) for building, testing and how
language changes are decided.

## Licence

MIT ([LICENSE](LICENSE)). Programs you build with Nox are yours: nothing in
them needs a notice. Third-party code is listed in
[THIRD_PARTY.md](THIRD_PARTY.md).
