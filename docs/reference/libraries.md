# What a Nox library promises

`std` and the libraries of the Nox project (media, gpu, ui and those that
follow) hold themselves to the same seventeen points, so that knowing one
helps with the next. A library of your own can use the same list, and the
[same checks](#the-checks).

## The seventeen points

One rule of the language stands above them: syntax never calls a procedure
the reader can't see. A library doesn't ask for syntax that would.

1. **Bad input is an error, never a crash.** Files, network data, fonts and
   markup come from strangers. Every reader has a fuzz test
   (`std.testing.fuzz`), run for some seconds on every change and for long
   each week.
2. **Huge input is refused before memory is taken.** Every reader takes a
   limit (`max_size` in the options), and what a file claims about its size
   is checked before anything is allocated for it.
3. **Nothing leaks, and running out of memory is an error.** Tests use
   `std.testing.allocator`, and the main entry points also run in
   `std.testing.run_out_of_memory`.
4. **Tests run on every system the README names.** One that is only built
   for is listed as that.
5. **It reads like `std`.** `T.new` and `T.from` make a value and `drop`
   ends it, the caller passes the allocator, and what can fail returns a
   `Result` with an error that says what went wrong and has `describe`.
6. **Every public name has a comment**, and the main ones an example.
7. **It is in the standard format and free of warnings**, on every system
   it is for.
8. **It imports only the public files of other packages.** Those are the
   ones in a package's own folder (`import("media")`,
   `import("media/image.nox")`). A file in a folder inside it can change or
   go at any time.
9. **Getting started works as written**, from `nox fetch` to a running
   program, with an example for each main use.
10. **Every repository has the same files**: `README.md`, `LICENSE`,
    `CHANGELOG.md`, `CONTRIBUTING.md`, `SECURITY.md`, `THIRD_PARTY.md` when
    parts of it come from elsewhere, and a `build.nox` whose `nox_version`
    is the oldest Nox it builds with.
    If its `build.nox` has [steps](tooling.md#steps), the files they make are
    in the repository too: they don't run for those who import the package.
11. **Versions are tagged**, and the changelog names what breaks.
12. **Speed and limits are public**: timings against the usual C library,
    and a list of what is missing.
13. **The common jobs are covered.** A helper that two programs write is
    moved into `std`, or into the library it belongs to.
14. **There is one place for each job.** No library repeats what `std` or
    another one does, and nothing has two names.
15. **Names are found by guessing.** A word means the same everywhere, and
    a name brought from another language gets an error that says Nox's own.
16. **Its design is studied before its first release.** One page
    (`docs/design.md`) names the designs it learned from, the mistakes it
    avoids, and the tests and timings that show it.
17. **The better way is as easy as the common one.** Where a system or a
    processor does a job better, the same call uses it, and still works
    where it is missing. Tests run both ways and compare.

## Names that people guess

Who comes from another library looks for its words. `guesses.nox`, beside
`build.nox`, says what the compiler answers when a name isn't there:

```nox
guesses := [
    .{ .of = "media", .words = "create_window init", .note = "a window is opened with `win := try media.Window.open(.{ .title = \"Hello\"& });`" },
    .{ .of = "media.Window", .words = "swap_buffers flip", .note = "a picture is shown by `win mut&.present(pixels, width, height)`" },
    .{ .of = "media.WindowOptions", .words = "width height", .note = "the size is `.size = [640, 480]`" },
];
```

```
game.nox:9:14: error: '*mut Window' has no method or field 'swapBuffers'
        win mut&.swapBuffers();
                 ^
note: a picture is shown by `win mut&.present(pixels, width, height)`
```

`of` is a module or a type as a program writes it (`gpu.Buffer(f32)` for all
the `gpu.Buffer`s). `words` are the names people look for (capitals and `_`
don't matter), a method, a field, a variant, a procedure or a type; `[]`
stands for `x[i]` and `for` for a loop over it. The note says how it is done,
best as code to copy. A word is looked for in the guesses about that type or
module first, then a name written nearly the same is, then the word in all the
others, with the name of what that note is about. The file is read when there
is an error and never otherwise, and nothing in it changes what a program
means. Two names for one thing would (point 14).

## The checks

`tools/library.nox` checks what a program can: points 6, 7, 8, 10 and 15. Run it
with a checkout of Nox beside the library:

```
nox run ../nox/tools/library.nox -- --target x86_64-windows --target aarch64-macos
```

It prints a line for each problem, then a line for each check, and its exit
code is 1 when there is something to fix:

```
ui/theme.nox:281: ThemeError has no `describe`
comments: 1 to fix
format: ok
warnings: ok
imports: ok
files: ok
guesses: ok
```

| Check | What it wants |
|---|---|
| `comments` | A comment above every name that the `export` list of a public file has, or above the name it stands for, and above every method of an exported type (`drop` and `describe` mean the same everywhere and need none). One comment does for a group of lines without an empty one between them, and for a method that is written once for each system. An error type has `describe`. |
| `format` | `nox fmt --check` |
| `warnings` | `nox check` of every public file finds nothing in the library, for this machine and for each `--target`, and so for the programs of `examples/` on this machine. Warnings in other packages are left to them. A file that needs the C headers of a target that aren't there is said not to be checked for it. |
| `imports` | No import of an inner file of a package that `build.nox` names |
| `files` | The files of point 10, and each `LICENSE-...` of the repository named in `THIRD_PARTY.md` |
| `guesses` | Each word of `guesses.nox`, if there is one, is a name that the library doesn't have (or a field, for those who call it), and the compiler answers it with its note. The names in the notes (`media.Window.open`, and in code `.poll(` or `.size = `) are there. |

`--skip CHECK` leaves one out, `--nox PROGRAM` is the compiler to use (`nox`
from the `PATH` unless given), and a folder at the end is the library's, when
it isn't the one you are in. Programs and tests (`examples`, `tests`,
`tools`, `docs`, `site`, `testers`, `benchmarks`, `testdata`) are formatted
like the rest, and what they declare needs no comment.

On GitHub, after the steps that build Nox:

```yaml
- name: Quality bar
  working-directory: mylib
  run: nox run ../nox/tools/library.nox -- --target x86_64-windows
```
