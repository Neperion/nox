# Instructions for AI tools

This program is written in [Nox](https://neperion.github.io/noxlang/), a
systems language that is newer than your training, or little of it was in
there. Don't guess from C, Rust, Zig or Go: look.

Before you write code, read
[What to use for what](https://neperion.github.io/noxlang/learn/what-to-use.html).
It says which part of Nox does which job, when threads, an event loop or the
graphics card pay off (and when they don't), and which habits to leave behind.
The address of every page of the documentation is in
<https://neperion.github.io/noxlang/llms.txt>.

## Look before you write a helper

- The standard library is in `lib/`, beside or above the folder of the `nox`
  program (follow the link, if `nox` is one). `lib/std.nox` starts with what is
  where, and each file in `lib/std/` with what it does.
- What `std` doesn't have may be in a library: `media` (pictures such as PNG
  and JPEG, fonts, sound, windows, gamepads), `gpu` (the graphics card, for the
  same arithmetic on millions of items) and `ui` (user interfaces). They are
  not in `lib/`. This downloads one and adds it to `build.nox`:

  ```sh
  git ls-remote https://github.com/Neperion/media HEAD       # prints the newest COMMIT
  nox fetch --save media https://github.com/Neperion/media/archive/COMMIT.tar.gz
  ```

  Then `image := import("media/image.nox");` works. A machine without a
  graphics card builds programs for one just as well.
- A C library needs no bindings: import its header.

## Write it the Nox way

- Work on many items goes on every core: `std.jobs` for a loop,
  `std.stream.Threaded` for many files. Small work stays plain code.
- A procedure that waits takes a `Stream`, one that allocates an `Allocator`.
- An error is returned (`Result(E, T)`, `try`), an absent value is a `?T`.
- A file made from other files before a build is a step in `build.nox`, a Nox
  program, and a second program or a build with options has a name there; no
  Makefile, no shell script
  ([how](https://neperion.github.io/noxlang/reference/tooling.html#steps)).

## Before you say it is done

```sh
nox fmt .
nox check main.nox             # no errors, no warnings
nox run main.nox
nox build main.nox -O safe     # the fast build, with checks
```
