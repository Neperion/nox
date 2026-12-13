# Bootstrap

The Nox compiler is written in Nox (`compiler/`), so building it needs a
Nox compiler. This folder is where a checkout gets its first one.

```
sh bootstrap/build.sh                     bin/nox, from whatever is there
sh bootstrap/build.sh --from seed         start again from the C seed
sh bootstrap/build.sh --from python       start again from the Python compiler
bootstrap\build.cmd [--from seed]         the same on Windows (cmd or PowerShell)
bin/nox run bootstrap/seeds.nox           write the seeds again, with bin/nox
```

`build.sh` makes `bin/nox` (`bin\nox.exe` on Windows) current with a C
compiler and nothing else: an existing `bin/nox` rebuilds itself when
`compiler/` or `lib/` changed; without one, the C compiler (`CC`, else
gcc, cc or clang) builds the seed of this machine into a first compiler,
and that first compiler builds `bin/nox`. Whichever way, `bin/nox` is the
Nox compiler built by the Nox compiler from the sources of the checkout,
with run-time checks (`-O safe`). It finds the standard library in
`../lib`, next to `bin/` (or in `lib` next to the executable). From
scratch it takes about two minutes. `build.cmd` does the same for
Windows without a POSIX shell (with gcc on the `PATH`), except that it
rebuilds every time. On Windows, `nox.exe` gets the Nox icon
(`windows/nox.rc`, `windows/nox.ico`, the moon of the brand kit),
compiled by `windres` and linked in; without `windres` it keeps the
default icon.

`tests/run.nox` and `playground/play.nox` run `build.sh` (`build.cmd` on
Windows) first when `bin/nox` is older than `compiler/` or `lib/`. On a
machine without a seed, `build.sh` builds the first compiler with the
Python compiler instead, when it is there (below).

## The seeds

`seed/x86_64-linux.c`, `seed/aarch64-linux.c` and `seed/x86_64-windows.c`
are `compiler/nox.nox` compiled to C for those systems (`nox c
compiler/nox.nox -O fast --target ...`), the way Zig keeps a WebAssembly
build of itself: with a seed, a checkout needs only a C compiler. The C
differs between systems (the size of `long`, the Windows API, the C
library's structures), hence one file each. The third line of a seed is
the C compiler command that builds it (`SEED` the file, `OUT` the
executable), with the libraries the compiler's `extern "lib"`
declarations need (the Windows seed links `-lkernel32 -lws2_32`; `nox c`
writes them on a `/* Link with: ... */` line). That is all `build.sh`
does:

```
gcc -std=gnu11 ... -w -O1 bootstrap/seed/x86_64-linux.c -o bin/nox-stage0 -lm
bin/nox-stage0 build compiler/nox.nox -O safe -o bin/nox
```

The first compiler must be in `bin/` to find `lib/`. A seed may also be
kept compressed, as `ARCH-OS.c.xz`; `build.sh` then unpacks it with `xz`.

A seed only has to be able to build today's `compiler/nox.nox`. Write the
seeds again (`bin/nox run bootstrap/seeds.nox`, or `-- TARGET...` for
some) when the compiler starts using something the
seeded compiler doesn't know (a new feature of the language or the
library), after `bin/nox` built from the new sources passes the tests.
The Linux seeds come out the same on any Linux machine (`seeds.nox`
writes the AArch64 one on x86-64 too). macOS builds from the Python
compiler (`sh bootstrap/build.sh --from python`, see below) until it gets
a seed, which has to be written on a Mac, since its C uses the system's
headers.

## The Python compiler

`noxc` is the first Nox compiler, in Python (stage 0, about 20,000
lines). It wrote the C of the first compiler in Nox, and it is frozen
since the compiler builds itself (roadmap phase 5): new language features
go into `compiler/` only. It is archived in its own repository,
[noxc](https://github.com/Neperion/noxc), and
stays to build a first compiler on a machine without a seed, and to make
a seed without trusting the previous one. Clone it as `bootstrap/noxc`
(the core repository ignores that folder):

```
git clone https://github.com/Neperion/noxc bootstrap/noxc
sh bootstrap/build.sh --from python
PYTHONPATH=bootstrap python3 -m noxc run examples/hello.nox
```

It has its own copies of the grammar (`noxc/grammar/`) and of the C
runtime (`noxc/runtime/prelude.c`), and is described in its
`INTERNALS.md`. The headers of `compiler/*.nox` name the part of it each
file follows by its path under `bootstrap/noxc/`.

While the compiler was being ported, `bin/nox` was compared with it on
every Nox file of the repository (tokens, syntax trees, formatting, lint,
modules, types, the types of expressions, C headers). Those comparisons
were retired once the port was done (2026-12-10): the Python compiler is
frozen, so they could only drift.
