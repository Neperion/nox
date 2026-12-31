# Bootstrap

The Nox compiler is written in Nox (`compiler/`), so building it needs a
Nox compiler. This folder is where a checkout gets its first one.

```
sh bootstrap/build.sh                     bin/nox, from whatever is there
sh bootstrap/build.sh --from seed         start again from the C seed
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
scratch it takes about half a minute on four cores. `build.cmd` does the
same for Windows without a POSIX shell (with gcc on the `PATH`), except
that it rebuilds every time. On Windows, `nox.exe` gets the Nox icon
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
writes them on a `/* Link with: ... */` line):

```
gcc -std=gnu11 ... -w -O0 bootstrap/seed/x86_64-linux.c -o bin/nox-stage0 -lm
bin/nox-stage0 build compiler/nox.nox -O safe -o bin/nox
```

The first command takes 40 seconds, on one core. A seed is therefore also
its own eight parts (the number is on its fourth line): with
`-DNOX_UNITS -DNOX_PART=1` (to 8; the first with `-DNOX_UNIT_MAIN` too)
the C compiler takes the declarations and an eighth of the procedures.
`build.sh` compiles all of them at once and links the objects. A C
compiler that doesn't optimize (`-O0`) is what makes this short: the first
compiler runs once, for ten seconds.

A seed knows only the language of its day. What the compiler reaches in
`lib/std` has to be written so that it can be built by one; `for_older_compilers`
in `compiler/nox.nox` tells std to leave out what is only faster with
something newer (`LEVELS` in `lib/std/scan.nox`).

The first compiler must be in `bin/` to find `lib/`. A seed may also be
kept compressed, as `ARCH-OS.c.xz`; `build.sh` then unpacks it with `xz`.

A seed only has to be able to build today's `compiler/nox.nox`. Write the
seeds again (`bin/nox run bootstrap/seeds.nox`, or `-- TARGET...` for
some) when the compiler starts using something the
seeded compiler doesn't know (a new feature of the language or the
library), after `bin/nox` built from the new sources passes the tests.
All four add about 6 MB to the repository's history. They come out the same
on any machine, since the compiler and the library read no C header for
these systems. A system without a seed
gets one the same way: `bin/nox run bootstrap/seeds.nox -- ARCH-OS`
where nox runs and that system's C headers are at hand.

## The Python compiler

`noxc` was the first Nox compiler, in Python (stage 0, about 20,000
lines). It wrote the C of the first compiler in Nox, and was frozen once
the compiler built itself ([phase 5](../docs/reference/history.md#phase-5-self-hosted)). Every supported system has
a seed now, so nothing builds with it any more: it is archived in its own
repository, [noxc](https://github.com/Neperion/noxc), as history. The
headers of `compiler/*.nox` name the part of it each file follows by its
path in that repository (`sema/types.py`, ...).

While the compiler was being ported, `bin/nox` was compared with it on
every Nox file of the repository (tokens, syntax trees, formatting, lint,
modules, types, the types of expressions, C headers). Those comparisons
were retired once the port was done (2026-12-10): the Python compiler is
frozen, so they could only drift.
