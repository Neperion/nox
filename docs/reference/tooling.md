# Nox tooling reference

Everything about `nox` as a program: its commands, the build, the test
runner, the formatter and the editor support. The language is in the
[language reference](language.md).

## Commands

```sh
bin/nox run   examples/hello.nox          compile and run (args after --)
bin/nox build examples/hello.nox -o hello build an executable
bin/nox build main.nox start.s glue.c     ... with assembly and C files linked in (-l NAME: a C library)
bin/nox build lib.nox --lib               a static library of its `extern f := proc` (--shared: .so/.dll)
bin/nox build file.nox --test -o tests    the program `nox test` would run, to run yourself
bin/nox test  file.nox                    run its `test...` procedures (--fuzz, --coverage, --bench: see Tests)
bin/nox check file.nox                    type-check every declaration
bin/nox audit file.nox                    list the unsafe sites (--std: the library's too)
bin/nox stack file.nox -O small           the most stack it can use (--limit BYTES, --all)
bin/nox size  file.nox -O small           its flash and RAM, and what takes the most (--all)
bin/nox c     file.nox -o out.c           emit the C code (its second line names the -l libraries, if any)
bin/nox translate-c a.c b.c -o out        translate C source files into Nox (see Translating C)
bin/nox fmt   file.nox|dir ...            format in place (--check: only report)
bin/nox lsp                               the language server for editors (stdin/stdout)
bin/nox fetch                             download the packages build.nox names (see Packages)
bin/nox fetch --save NAME URL             add a package to build.nox with its hash (--target T: one target's download)
bin/nox build                             every program that build.nox names (see Programs)
bin/nox build NAME                        the one of that name (run, test, check... take one too)
bin/nox step                              the steps of build.nox (see Steps); step NAME runs one now
bin/nox step --check                      run them again; fail if a made file changes (for CI)
bin/nox init [DIR]                        start a program: main.nox, build.nox and AGENTS.md (see below)
bin/nox setup                             give .nox files the Nox icon for this user (--remove: undo)
bin/nox install                           install this compiler for this user, on the PATH (--into DIR: the files only)
bin/nox version                           the release and the system it runs on (also --version)
bin/nox tokens|ast|typed file.nox         debugging views
```

Options: `-O MODE` (`debug`, the default, `safe`, `fast` or `small`, Zig's
four build modes), `--target ARCH-OS` (`x86_64-windows`,
`aarch64-linux`, `arm-freestanding`, ...; default: what the C compiler builds for), `--cc NAME`
(another C compiler), `--cpu NAME` (the processor: the C compiler's
`-mcpu`, for x86 its `-march`), `--cflag FLAG` (any other C compiler flag, for every C file,
the link and the C headers the program imports: `--cflag -I/opt/x/include`), `-T FILE` (a linker script), `--keep-c`, `--warnings-as-errors` (or `-Werror`: any
warning stops the build, and makes `check` fail), `--sanitize` (`build`,
`run`, `test`: see Building), `--backend c` or `--backend native` (`build`,
`run`, `test`, `stack`: see Building).

`check`, `build`, `run` and `test` compile every procedure of the
program's own files, whether something calls it or not. The library's
files are checked whole by its own tests instead (`tests/run.nox`), so a
program doesn't pay for all of it. Code for other systems is left out the
usual way: a branch on `builtin.target.os` that can't be taken isn't
compiled, nor is a procedure that only such branches use (a Linux-only
helper in a build for Windows), and a C header (`posix_poll :=
import("poll.h");`) is imported only where it's used, so `check` on
Windows doesn't need `poll.h`. A `namespace { }` that only such a branch
names is left out whole. `check --target` checks for another system. A
procedure that nothing uses at all is still checked, and so is a method
(the library calls some by name alone: `format` for `{x}`).
`check` keeps what it found in the cache described below: the next one
looks again only at the files that changed and those that use what
changed in them, and says the same as a whole check. On the compiler
(100,000 lines) that takes 80 ms after an edit instead of 560, and 25 ms
when nothing changed. `NOX_CACHE=off` checks everything.

The C preprocessor's work on those headers, most of the time of a small
build, is kept in a cache: `~/.cache/nox` (`$XDG_CACHE_HOME/nox`;
`~/Library/Caches/nox` on macOS, `%LOCALAPPDATA%\nox\cache` on Windows;
`NOX_CACHE_DIR` names another folder, `NOX_CACHE=off` turns it off). An
entry belongs to one C compiler (its contents), its flags and the
variables that change where it looks (`CPATH`, ...), and is used only
while every file the preprocessor read is unchanged and no file of the
same name has appeared earlier on its path; a header it didn't find is
remembered too, until it appears. Hello world builds in 0.19 s instead of
0.46 s. With the native code generator the cache also keeps the object of the C
that stays beside the machine code (the runtime, the globals' data),
checked the same way against the headers it read; most edits leave that
C unchanged, so it is compiled once. So are the C and assembly files
named on the command line (`nox build app.nox sqlite3.c`): each file's
object is kept until the file, a header it read, the C compiler or its
flags change, or a header appears where it would be found first. (Not of
a file that has the assembler read others, `.incbin`, nor with flags
that name or make other files, as `-fprofile-use`: it is compiled in
every build.) Those to compile are compiled side by side, while the Nox
code is. The cache is shared by every
project and safe for builds running at the same time. As in Go's build
cache, an entry not used for five days is removed. And the cache keeps to
5 GB: past that, the entries used longest ago go, but for those of the
last hour (`NOX_CACHE_SIZE=2000` makes it 2000 MB; the packages of `nox
fetch` don't count). A build looks for both on a thread beside its own
work, once a day or when builds have written an eighth of that size.
Deleting the cache costs only time.

A program built through C (see Building) is written as several C files,
which the C compiler compiles side by side, one per core; the cache keeps each
file's object, so a file whose C didn't change isn't compiled again.
There are 6 to 12 of them, fewer in a program of less than about 1,000
lines and more in one past 50,000, whose files have about a megabyte of
C each. A module stays in the same file from build to build, and the C
names don't depend on the rest of the program, so an edit changes only
the files of the modules it touches (and the first file, with the data,
when it adds a string or a global). In an optimized build, a procedure
that was edited and those around it move to a small C file of their own:
the first edit there compiles the file they were in again, the next ones
only the small one. On four cores a terminal editor of 3,000 lines
builds with `-O safe --backend c` in 1.6 s instead of the 4.2 s one file takes, and
in 0.7 s after an edit. The compiler (109,000 lines) builds
so in 43 s, in 3 to 9 s after a first edit in a procedure, and in
2.7 s after the next ones; a 350,000-line program's
debug build through C takes 15 s instead of 51 s, and 4.4 s after a
one-line edit. A procedure that no other file names stays `static` in
its own, and an optimized build copies into a file the small procedures
it calls, and a larger one (up to 8 KB of C) that only it calls, in a
loop, so the C compiler inlines them as in one file; it can't inline the
others across files, which makes the compiler built that way about 2.5%
slower, and those copies make a program of a few thousand lines 10 to
20% larger. With `-O small`, which is for the smallest program, one is
several files only from about two megabytes of C on. A page or a kernel
is several files like any other program: an `-O fast` page made with the
`ui` library is built in 2.4 s instead of 10, and after an edit in 0.4 s.
`--keep-c`,
`--coverage`, fuzzing, libraries, programs for a microcontroller built
through C but in a debug build (the copies would fill its flash), and
programs that ask `builtin.stack_need` at run time (std.Stream's evented
tasks do) are one file; `NOX_C_UNITS=N` asks for about N files of
procedures whatever the size (`1`: one).

A build whose files haven't changed since the last one of the same
command line is skipped. A build that succeeds leaves an entry in the
cache, named by the command line (without the program's arguments,
after `--`), the current folder, the compiler, the target and its C
compiler, and the variables that change what it makes (`NOX_LIBC`,
`CPATH`, ...). The entry lists what the build depended on: every file it
read (the program's, the library's, `builtin.read_file`'s, a build.nox,
C and assembly files on the command line and the headers they include,
a linker script) with the hash of its contents; the places an `import`
looked before the file it took, since a file put there later would be
taken instead; the C headers it took from the cache; and its packages'
libraries. When none of these has changed, `nox build` leaves the
program it wrote where it is (when that is still there, unchanged), and
`nox run` and `nox test` run the program they keep beside the entry; the
warnings are written again. The compiler's debug build takes 18 ms that
way instead of 2.4 s, and hello world's 13 ms instead of 0.15 s. As in
Go, the C library and the other libraries the linker finds on its own
(`-lm`) aren't looked at: after updating them, `NOX_CACHE=off` builds
everything. `--keep-c`, `--js` and the variables that print what a build
does (`NOX_DUMP_IR`, `NOX_NATIVE_REPORT`, `NOX_PROVE`, `NOX_GAPS`) always build. A
later build of the same command line replaces the entry, so there is
one per program and command line.

What the cache keeps of the program's modules isn't tied to the folder:
the first build in another checkout of a project, or a worktree, takes
over what a build of the first one kept, for all that is the same. The
compiler itself is built in 0.8 s that way, and in 1.6 s from nothing.

`nox setup` tells the system that `.nox` files are Nox source files, so
that file managers show them with the Nox icon. It is for an unpacked
archive or a checkout: the Windows installer and the Linux packages do
the same when they install Nox. On Windows it writes, for the current
user only (`HKCU\Software\Classes`), the file type `Nox.Source`, whose
icon is the second one in `nox.exe` and which VS Code opens when it is
installed; run it again if `nox.exe` moves. On Linux and the BSDs it
writes the shared-mime-info type `text/x-nox` and its icon under
`$XDG_DATA_HOME` (`~/.local/share`) and runs `update-mime-database`.
On macOS there is nothing to do: `Nox.app`, from the installer, declares
the type. `nox setup --remove` undoes it, and `nox setup --into DIR`
writes the two Linux files under `DIR` (a package's `usr/share`)
without registering anything.

`nox init` starts a program in the current folder, and `nox init DIR` in
`DIR`, which it makes: `main.nox`, a program that says hello; `build.nox`,
with the `nox_version` it was made with; and `AGENTS.md`, instructions
that AI coding tools read by themselves. It tells them what they can't
know of Nox: to read [what to use for what](../learn/what-to-use.md), where
the library is, and how to get `media`, `gpu` and `ui`. Add what is special
about your program, or delete it if no such tool works on it. Files that are
there already stay as they are, and a folder that has `.nox` files gets no
`main.nox`, so it can be run in an older project too.

`nox install` installs the compiler that runs it, and its standard
library, for the current user, so that every project and the editor use
one nox, as Go, Zig and rustup do: on Windows in
`%LOCALAPPDATA%\Programs\Nox` (`bin\nox.exe`, `lib\`), where the
installer puts it, with `bin` added to the user's `PATH`; elsewhere in
`~/.local/share/nox` (`$XDG_DATA_HOME/nox`) with a link
`~/.local/bin/nox`. Then the installed nox runs `nox setup`. From a
checkout of the compiler: `bootstrap\build.cmd` (or `sh
bootstrap/build.sh`), then `bin\nox install`. The checkout's `bin/nox`
stays the compiler being worked on; the installed one changes only when
it is installed again. It replaces what was there; a running `nox.exe`
(an editor's `nox lsp`) is renamed to `nox.old0.exe` and deleted by the
next install. `nox install --into DIR` copies `bin` and `lib` into `DIR`
and does nothing else.

## The compiler itself

`bin/nox` is `compiler/nox.nox` built by the Nox compiler:
`sh bootstrap/build.sh` (`bootstrap\build.cmd` on Windows) makes it, from
the C seed of the system (`bootstrap/seed/`) the first time, then by
itself whenever `compiler/` or `lib/` changed; a C compiler is all it
needs ([`bootstrap/README.md`](../../bootstrap/README.md)).
It finds the standard library in `lib` next to its executable or one
folder up (`bin/../lib`), else in `lib` of the current folder.
`bin/nox run tests/run.nox` builds it again first when it is out of date,
then runs the suite with it.

## Audit

`nox audit file.nox` checks the program as `check` does and lists every
place that uses a feature whose mistakes Nox doesn't catch (the holes of
[safety catalogue](safety.md), section 3), one per line, then a count per kind:

```text
main.nox:16:18: many-item pointer: index into '[*]u8' (no length to check)
main.nox:22:30: pointer cast: '[*]u8' to '*u16' (the memory must hold a 'u16')
2 sites in 1 file: 1 many-item pointer (U1), 1 pointer cast (U6, U7) (rows of docs/reference/safety.md)
covers: the -O debug build, its run-time checks on; the program's own files and the instances it makes (--std adds the standard library's); not the mistakes no line marks, such as using memory after it is freed (U2-U4, U8)
```

The last line says what the list covers. It is for one build mode (`-O
fast` and `-O small` turn every check of safety.md section 1 off, which
the line says), and it is an inventory of marked operations: an empty
list doesn't show that every pointer stays valid or that memory is freed
once (U2 to U4), nor that threads don't race (U8); those need tests,
`--sanitize` and the `DebugAllocator`.

The kinds: `many-item pointer` (indexing, slicing or arithmetic on a
`[*]T`), `pointer cast` (`T.from` making a pointer from an integer, or
changing what a pointer points to; viewing memory as bytes is left out),
`unconst`, `union.raw` (reading a variant: writing one is left out),
`extern call`, `system call` (`std.os.linux.syscall`), `assembly`
(`builtin.assemble`: global assembly, and inline assembly, which says
whether it may touch memory), `UTF-8 on trust`
(`(*str).from_unchecked(bytes)` and `text.bytes_unchecked()`: text the
code must keep UTF-8), `mapped file` (`file.map(s)` and
`std.os.map_file`: bytes another program can change) and `safety off`
(`builtin.set_runtime_safety(false)`). Nox has no `unsafe` blocks: this
list is how the code to review is found. Only compiled code is seen: every
procedure of the program's own files, and generic procedures where they
are instantiated. The standard library's sites are left out unless
`--std` is given. The exit code is 0 when the program compiles, whatever
it lists.

## Stack

`nox stack file.nox` tells the most stack the program can use from
`main`, for the build mode and target given (`-O small --target
arm-freestanding --cpu cortex-m3 --cc arm-none-eabi-gcc`: the C compiler
runs as `nox build` runs it), and the deepest calls:

```text
main.nox, small build: at most 2184 bytes of stack from main
deepest calls (bytes, procedure):
      48  main (C entry)
     112  main              main.nox:40
 inlined  parse             main.nox:12
    1904  decode            main.nox:25
not counted: calls into C (memmove, write): their own stack use comes on top
```

The program is the one `nox build` makes, so inlining and optimization
are counted, and what earlier builds kept is taken from the cache; asked
again when nothing changed, the report is told again. Where nox makes the
machine code itself, the procedures count their own frames (the return
address, the saved frame pointer, the locals and what a call passes on the
stack) and the calls they make, and no C compiler is needed. Without an
OS, the start-up in C is measured as below, once (the cache keeps its
frames).

In a program built through C, or with procedures that need C, the frames
are the C compiler's (`-fstack-usage`, which gcc and Clang both have; for
Clang on x86-64 the return address and, in a procedure that calls
nothing, the 128-byte red zone are added, since it counts neither). The
calls are those the program makes as written, read from its C after the
preprocessor (`cc -E -C`), so a call the C compiler turns into a loop
still counts as recursion.

A call through a procedure pointer can reach every procedure taken as a
pointer of its type (`f&`, an `Allocator`'s
procedures); a Format can run only Formats made by the procedures above
it, since a Format can't be kept. A panic counts with its printing, and
a panic while printing one stops at once.

When a procedure can call itself, directly or not, the stack has no limit:
the report names the cycle and the bytes each round adds, and gives the
total with each recursive procedure active once. A cycle that needs a call
through a pointer (an arena on an arena: `Allocator` procedures calling
`Allocator` procedures) is counted once and listed with what each extra
round would add. Calls into C libraries aren't counted, and neither are
procedures given to C code (a thread's entry, an `atexit` procedure),
which are listed with their own worst case. std's assembly for a chip
(64-bit division, floats without an FPU) says what each procedure takes,
so a program that calls it is counted whole. `--limit BYTES` exits with 1
when the program can use more (or has no limit), for a build script;
`--all` also lists every procedure with the most stack used from it.

Without an OS the count starts at the reset handler, and each interrupt
handler of `options.interrupts` is listed with its own worst case: it
runs on the same stack, on top of whatever it interrupts, so the report
adds the deepest one (and the 32 bytes the processor saves on entry) for
a total, which `--limit` checks. Interrupts that nest, or the FPU's
registers, take more. A handler written in assembly or C (an `extern`
procedure) has no frame to count: the report names it as not counted,
and its own stack use comes on top.

The same numbers size the stacks of `std.stream.Evented`'s tasks:
`builtin.stack_need(p)` asks for them in a program, and the build then
compiles it once more with `-fstack-usage` to fill them in (0 where
there is no limit or the C compiler can't tell); a build whose machine
code is nox's own takes that code's frames. Of a procedure
named in the call (`builtin.stack_need(run&)`) the number is known
while compiling, for a static stack without an OS: the build measures
the program, then makes it again with the numbers (see the language
reference). The cache keeps them, so a build after an edit starts with
the last ones, and makes the program once when they still hold.

## Size

A build for a target without an OS ends with one line on what the
program takes, against the chip's memory when the chip package or
`options.memory` gives it (see Building):

```text
blink.elf: flash 3 KiB of 512 KiB (0.6%), RAM 8 B of 128 KiB (0.1%) + stack
```

Flash is code, constants and the first values of the data; RAM is the
data and the zeroed data. The stack comes on top: `nox stack` tells how
much. Off a chip (a kernel for `x86_64-freestanding`, or a Linux program
given to `nox size`) the line names the parts instead: `kernel.elf: code
and constants 3.6 KiB, data 4 KiB + stack`. `nox size file.nox` makes the
same program as `nox build` with the same options, and says what takes the
room, the ten biggest of each kind (`--all`: every one), with the
procedure or global and where it is declared:

```text
tests/freestanding/chip_irq.nox: flash 3 KiB of 4 MiB (0.1%), RAM 8 B of 4 MiB (0.1%) + stack

  bytes  code (flash)
    692  __udivmoddi4 (C)
    184  nox_rt_panic (runtime)
    170  pad  builtin/format.nox:86
    138  an f-string  tests/freestanding/chip_irq.nox:32
         ...

  bytes  constants (flash)
    128  _table  std/start/cortex_m.nox:140
     37  4 string literals

  bytes  data (RAM)
      4  fired  tests/freestanding/chip_irq.nox:17
      1  panicking  std.nox:130
```

`(runtime)` is the C prelude's (start-up, panic and exit), `(C)` a C
library's (here libgcc's 64-bit division) or a C file's given to the
build. It reads the ELF file the build writes, so it works for
targets without an OS and for Linux, not for Windows or macOS programs.
A constant the program computes is a constant here too, kept in flash:
only what it changes takes RAM.

## Translating C

`nox translate-c [--cc CC] [-I DIR]... [-D NAME[=VALUE]]... [-U NAME]... [-o DIR] FILE.c...`
turns a C program or library into Nox, like `zig translate-c`: each
file goes through the C preprocessor (with the `-I`/`-D`/`-U` flags the
C build uses), and its functions become Nox procedures that do what the
C does, literally. The output is faithful, not tidy: the C names stay,
`i++` is `tc.post_inc(i mut&)` where its value is used, a `goto`
becomes a labeled block or loop. Tidying it is left to you, with the
compiler's checks behind you. In `DIR` (default `translated`):

- `x.nox` for each `x.c`, and `x_h.nox` for each header of the project
  it includes (its types, constants and declarations, imported by the
  files that include it). Headers of the system (found with
  `cc -E -v`) are not translated: `_sys.h` includes them, with the `-D`
  definitions, and every file imports it.
- `root.nox`, which imports every file: build `root.nox` (it has the
  C `main`, if one of the files has one) or use it as a library.
- `x_c.c` for what stays C. Functions Nox can't express yet stay C:
  variadic definitions, functions taking a `va_list`, and functions
  calling `setjmp`. The file is the original source minus the
  translated functions (`#line` keeps the C compiler's messages on the
  original lines). A global C code can see is defined there too, since
  Nox defines no data symbols: the Nox side declares it `extern`. When
  a file keeps C functions, its `static` functions and variables that
  both sides use (and its constant structs and arrays, whose addresses
  may be compared) live in C once: `x_c.c` gives each an extra name,
  `nox_c_name`, with gcc's `alias` attribute (ELF targets, gcc or
  clang), and the Nox side uses that name.
  Build them together: `nox build root.nox x_c.c --cflag -IDIR`; the
  command prints the exact line.

Translation details worth knowing: a `static` local of a function is a
file-level `static` named `function_name`; a struct whose last member
is an array of 0 or 1 items is read as a flexible array member (the
"struct hack", as gcc does); a comma operator becomes statements before
the one using it; C's unspecified evaluation order becomes Nox's left
to right. Bitfields go where the System V ABI puts them, in packed
`using` members of 1, 2, 4 or 8 bytes that also take in the plain
fields sharing their bytes (`u8 flags; unsigned kind : 2;`), so every
struct has C's size and offsets. gcc's builtins for byte swaps, bit
counts, overflow checks and atomics become `std.math` procedures,
`tc.add_overflow` and `import("builtin").atomic_load`/`atomic_store`
(others keep their function in C). Comparing two pointers with `<`
compares addresses (`tc.address`), and `p - q` of two null pointers is
0 (`tc.distance`), as C compilers make them. A local struct or array of
up to 1 KiB starts zeroed. A C name that is one of the translation's
own (`C`, `std`, `tc`) gets `_c` added. A construct with no translation (rare) becomes a
`compile_error` naming it, at the place it is used. Tested on zlib
(150 functions, 2 stay C), Lua 5.4 (1072 of 1080) and SQLite 3.47
(3869 of 3923, with its test harness), whose own test suites pass with
the translation, at about the C program's speed in `-O safe`; the
checks found misaligned pointers in Lua (`lstate.c`) and SQLite
(`fts5_hash.c`), and the struct hack read past its declared array.

## Tests

`nox test file.nox` builds the file in test mode (`builtin.is_test()` is
true) and runs every top-level procedure whose name starts with `test` and
takes no parameters. `--filter TEXT` runs only those whose name contains
TEXT. A test fails when it returns an `err` or leaves allocations of
`std.testing.allocator` unfreed, and is skipped when it returns
`std.testing.skip(reason)`. Failing tests print an error return trace.
`nox build file.nox --test -o tests` makes that program without running
it: to run it elsewhere (another machine, a browser), or under a debugger.

**Fuzzing.** A test can hand `std.testing.fuzz` a procedure taking bytes
(`proc(input: *[]u8) -> Result(Error)`): `nox test` runs it on the inputs
it has, an empty one, the `seeds` of its options and the files of
`testdata/fuzz/TEST/` beside the test's file (TEST: the test's name, or
`.name`), and fails if one fails. `nox test --fuzz` searches for new
inputs until one fails, and `--fuzz=TIME` (`30s`, `10m`, `2h`) stops after
that long; `--filter` picks the test. A run fails when the procedure
returns an error, leaves an allocation of `std.testing.allocator` unfreed,
panics or crashes, and the input that failed is written to that folder,
named by its hash, so every `nox test` after runs it. The search is
guided as AFL's and libFuzzer's are: the program tells which ways its code
goes and what it compares. An input that reaches code no other input
reached is kept and mutated in turn, and where an input has one of two
numbers or texts that were compared, the other one is tried in its place.
`--fuzz` builds `-O safe` unless `-O` says otherwise, and needs no C
compiler; `builtin.is_fuzz()` is true. With C files on the command line,
`--backend c` or `--target x86_64-macos` the program is built through C, so
that the search is guided in C files too, and the C compiler has to be
gcc 12 or later, or Clang (`-fsanitize-coverage=trace-pc,trace-cmp`).

```nox
test_parse_json := proc() -> Result(Error) {
    return testing.fuzz(proc(input: *[]u8) -> Result(Error) {
        if json.parse_value(testing.allocator, input).ok => parsed: {
            p := parsed;
            p mut&.drop();
        }
        return .ok;
    }, .{ .seeds = ["{\"a\": [1, 2.5]}"&]& });
};
```

```sh
nox test parse.nox --fuzz=1m --filter json
```

**Coverage.** `nox test --coverage` and `nox run --coverage` count how
often each statement of the program's own files runs (the library's
aren't counted) and print, per file, the share of lines with statements
that ran and the lines that never did; `--coverage=FILE` also writes them
in LCOV, which editors show beside the code (VS Code's Coverage Gutters,
...). A procedure that nothing calls has never run, whether a test forgot
it or no one needs it. Left out are procedures that only code for another
system calls (`if builtin.target.os == .windows`), those that ran while
compiling, and tests that `--filter` left out. The program writes its
counts when it ends, a panic included.

```
coverage:
  parse.nox: 92.0% of 50 lines
    never run: 31-33, 47
  total: 92.0% of 50 lines
```

**Benchmarks.** A test can hand `std.testing.bench` a procedure:
`nox test` runs it once, so it stays tested, and `nox test --bench`
(`--bench=TIME`: longer than the second it takes by default) runs it in
batches of at least 10 ms and reports the median time of a run, the
fastest batch's, and how much the middle 80% of batches differ. `--bench`
builds with `-O fast` unless `-O` says otherwise. `std.testing.keep(x)`
keeps the C compiler from leaving out work whose result nothing uses.

```
bench test_sort_speed: 82.8 ns per run (fastest batch 64.3 ns, ±2%, 90 batches of 121496)
```

## Formatting

`nox fmt file.nox ...` rewrites files in the standard format (described
under "Standard format" in the [language reference](language.md)); `--check` only reports the
files it would change, and `nox fmt -` formats standard input. A
directory stands for every `.nox` file under it, in name order, its
hidden directories (`.git`) left out: `nox fmt --check compiler lib`. A long
list goes one item per line by ending it with a trailing `,` or `;`.

## Building

- **Build modes**, Zig's four under short names: `-O debug` (the default:
  runtime safety, debug information), `-O safe` (Zig's ReleaseSafe:
  optimized, runtime safety kept), `-O fast` (ReleaseFast: optimized, no
  runtime safety) and `-O small` (ReleaseSmall: optimized for size, no
  runtime safety). The C compiler's flags for each
  are in `grammar/backend.json` (`mode_flags`). `builtin.mode` is the mode,
  a compile-time `builtin.OptimizeMode` (`.debug`, `.safe`,
  `.fast`, `.small`).
- **Sanitizers**: `--sanitize` builds with the C compiler's
  AddressSanitizer and UndefinedBehaviorSanitizer
  (`-fsanitize=address,undefined`), which catch what Nox's own checks
  don't: use after free, overflows of C buffers, leaks (reported when the
  program ends), undefined behavior in C code linked in.
  `--sanitize=thread` (or any list `-fsanitize=` takes) picks others:
  ThreadSanitizer finds data races. They need the compiler's runtime
  libraries: gcc and clang have them on Linux and macOS, MinGW's gcc on
  Windows doesn't. Best with `-O debug`; `nox test --sanitize` runs the
  tests under them. `std.heap.DebugAllocator` tells AddressSanitizer
  which memory it has freed, so a read through a stale pointer is
  reported even while the block is held back from reuse; `debug` and
  `safe` builds do the same for Valgrind when `valgrind/memcheck.h` is
  installed (`valgrind ./program`).
- **The native code generator** makes the machine code of every
  procedure itself, without the C compiler (internals.md, "The native
  code generator"). A program for Linux on x86-64 or AArch64 that uses no
  C (no C header, `extern` C function, C or assembly file or `-l`
  library) is then assembled and linked by nox too, into one static
  executable, so no C compiler is needed at all, whatever system it is
  built on (hello world: 56 KB; `NOX_LINK=cc` links it with the C
  compiler instead: 93 KB). So is one for x86-64 Windows, with the C
  runtime that is part of Windows 10 and later (`ucrtbase.dll`), also if
  it declares `extern` procedures of Windows' DLLs or of that runtime, and
  one for macOS on Apple silicon, with the libraries that are part of
  macOS (it runs on macOS 11 and later, or from the version that
  `MACOSX_DEPLOYMENT_TARGET` names). Libraries for these systems are made
  the same way: `--lib` never needs a C compiler where the code uses no C
  (threads do on Linux, where a library has the C library's), nor
  does `--shared` for Windows and macOS; for Linux it asks the C compiler,
  once, where the C library is. A program
  that uses more of C, nox links with the C
  library itself, and the C compiler compiles only what is C in it (C
  files, a header's inline functions). It builds the programs for x86-64
  Linux, x86-64 Windows, AArch64 Linux and macOS on Apple silicon by
  default (`build`, `run`, `test` and `stack`;
  not with `--sanitize`, whose checks are compiled into the C, and an
  optimized one not with `--cpu`, nor with a `--cflag` that tells the C
  compiler how to optimize, `-m…`, `-f…` or `-O…`, but for those that ask
  what this code does anyway, such as `-fno-strict-aliasing`), and so the
  modules of `wasm32-freestanding`, a page's (see "WebAssembly"), and
  kernels and programs for the usual Arm microcontrollers (see "Without
  an OS"); `--backend c` builds them through C instead. The other
  targets go through C. In an optimized mode Nox's own optimizer then
  works on the program (internals.md, "Optimized builds"): on x86-64,
  programs run about as fast as through gcc at `-O3` (a recursive
  Fibonacci takes twice as long) and are built eight to eleven times
  faster (the compiler, 109,000 lines, in 4.7 s). With `-O small` they
  are between a third smaller and 5% larger than through gcc at `-Os`
  (hello world 11 KB, not 17; the compiler 13% smaller) and run about as
  fast. On AArch64 they are built four times faster and more (the
  compiler in 5 s, not 97), and run about as many instructions as gcc's
  (recursion up to three times as many with `-O safe`); with `-O small`
  they are up to 4% larger than gcc's (the compiler 14% smaller, hello
  world 13 KB, not 68). The cache keeps what became of each procedure,
  so after an edit only that procedure is optimized again, and those it
  could be inlined into: the compiler is then built in 1.1 s. On x86-64,
  arithmetic on several numbers at once is SSE2's, as every such
  processor has it: for AVX2 there are procedures that take a proof from
  `std.cpu` (on Linux; [Procedures for newer processors](language.md#procedures-for-newer-processors)),
  or `--cpu x86-64-v3` (or `native`) for all of the program, through C.
  The machine code is made on every core once the procedures are
  lowered. A debug build of the compiler (80,000 lines) takes 2.7 s this
  way on four cores, and 14 s through C. `NOX_NATIVE_REPORT=1` prints
  how many procedures it made, and why any others are C; `NOX_TIME=1`
  how long each step of the build took.
- **Windows without a console**: `--cflag -mwindows` makes a program with
  windows of its own, in any mode and without a C compiler
  ([A Windows program](../learn/windows.md)).
- **The C compiler**: `--cc NAME`, else the first of `gcc`, `cc`, `clang`
  found on the `PATH` (a program that uses no C needs none on x86-64
  Linux, nor for WebAssembly). On Windows, when none is, nox looks in MSYS2's
  environments (`MSYS2_ROOT`, else `C:\msys64`, ...: `ucrt64`, `clang64`,
  `mingw64`, ... in that order) and puts the one it uses on the `PATH` of
  the programs it runs, which need its DLLs.
- **The target**: `--target ARCH-OS` (`x86_64-linux`, `x86_64-windows`,
  `aarch64-macos`, ... listed in `grammar/backend.json` `targets`); by
  default, what the C compiler builds for. The C compiler is the authority:
  its predefined macros give the OS, the CPU, the byte order and the sizes
  of C's types, so `usize`, the layouts (`T.size`) and `import("c")` always
  agree with the C code. For another target, nox runs the C compiler named
  by `--cc`, or tries the target's cross compilers (`x86_64-w64-mingw32-gcc`,
  `clang --target=...`); without one, `check` and `c` still work, with the
  facts from the table. Layouts follow the target's ABI (on 32-bit x86
  Linux, 8-byte integers and doubles are 4-aligned in structs); the
  generated C checks every struct's size and alignment with
  `_Static_assert`.
- **Without an OS**: the `ARCH-freestanding` targets (`arm`, `riscv32`,
  `aarch64`, `x86_64`) build for a machine with no operating system and no
  C library (`.freestanding` in `builtin.target.os`), with Clang
  (`clang --target=arm-none-eabi -ffreestanding`) or the compiler of
  `--cc`. What the target needs is set up by default, so a program is its
  `main` plus a linker script:

  ```sh
  nox build blink.nox --target arm-freestanding --cpu cortex-m4 -T board.ld -O small
  ```

  A program for `x86_64-freestanding` or `aarch64-freestanding`, a kernel
  say, is machine code made by nox itself, as this machine's programs are;
  the C compiler assembles its `builtin.assemble` text, compiles the few
  procedures below that C has (`memcpy`, `nox_rt_exit`...) and links it
  all with the script. The machine code never writes below the stack
  pointer (the C does unless a `--cflag -mno-red-zone` tells it not to,
  as x86-64 kernels must), names code and data by their distance, and has
  its 128-bit division and float conversions from std, not from libgcc.
  It does use the vector registers, for copies too: a kernel whose
  interrupts don't save them is built with `--cflag -mno-sse`
  (`-mgeneral-regs-only` on AArch64). That flag, like any other `-m…`,
  `-f…` or `-O…` that asks for what this code doesn't do already, leaves
  the whole program to the C compiler, in debug builds too.

  So is a program for `arm-freestanding` with `--cpu cortex-m0`,
  `cortex-m0plus`, `cortex-m1`, `cortex-m3`, `cortex-m4`, `cortex-m7` or
  `cortex-m33`, in any mode: Roost, a small system for a Cortex-M3, is
  built again in 0.05 s after a line is changed, a debug build or one
  with `-O small` (through Clang: 0.15 to 0.3 s, and 0.6 s). With
  `-O small` its flash is 11.2 KiB, and 11.4 KiB through Clang. Clang, or
  the compiler of `--cc`, still compiles the start-up code, which the
  cache keeps, and the program's C files, and is asked how it would
  link. Floats are computed in integer registers, as Clang does it for
  these names; `--cflag -mfloat-abi=softfp` has them computed by the FPU
  of a Cortex-M4, M7 or M33. `-mfloat-abi=hard`, another `--cpu` or a
  flag of the kind above leaves the program to the C compiler.

  There is no C `main`: the start-up code calls `nox_start`, which calls
  `main` (globals are data, set by the start-up code's copy of `.data`). On a Cortex-M (`--cpu
  cortex-m...`, or `-mcpu=cortex-m...` in a `--cflag`) the start-up is
  built in: std builds the vector table while compiling
  (lib/std/start/cortex_m.nox, in every program, with `std` or without)
  and puts it in the `.vector_table` section; the prelude's
  `Reset_Handler` copies `.data` from flash, zeroes `.bss` and turns the
  FPU on; the core's exceptions go to the handlers that `options` names
  (below), or else to weak C functions with CMSIS names
  (`SysTick_Handler`, `HardFault_Handler`...) that wait forever and that
  C code can replace. The linker script places `.vector_table` at the
  start of flash and defines `_estack`, `_sidata`, `_sdata`, `_edata`,
  `_sbss` and `_ebss`, as vendors' scripts do (tests/freestanding/mps2-an385.ld
  is one). The link gets `-nostdlib`, plus the matching GCC's libgcc when
  one is installed (`arm-none-eabi-gcc`), for what the processor lacks
  (64-bit division on a Cortex-M, floats without an FPU). Without one
  (Clang alone), the program gets std's own helpers instead, under the
  names the C compiler calls on Arm and 32-bit RISC-V:
  division, multiplication and shifts (std/start/compiler_rt.nox) and
  `f32`, `f64` and `f16` arithmetic, comparisons and conversions
  (std/start/compiler_rt_float.nox). These are written in Nox; on Arm
  division and the arithmetic of `f32` and `f64` are assembly
  (std/start/arm_wide.nox and arm_float.nox): on a Cortex-M3 an `f64`
  addition or multiplication takes about 60 instructions, a division
  about 100; on a Cortex-M0 about 90, 170 and 250. The half-float
  conversions Clang calls on Arm (`__aeabi_f2h`...) come from std with libgcc too, which
  has them under GCC's names alone. On Arm and 32-bit RISC-V each
  procedure and static goes in a section of its own and the link keeps
  only what the program reaches (`--gc-sections`), so a helper takes
  flash only in a program that calls it (an empty Cortex-M program is
  0.4 KB): the linker script must KEEP the vector table, as vendors'
  scripts do, and a static with a `linksection` stays even if nothing
  names it (C's `retain`). The end of `main` calls
  `nox_rt_exit(code)`, which waits forever unless the program (or a board
  package) defines it in C. What changes in `std` goes in one `options`
  declaration of the root file (the one given to `nox build`), which it
  exports like any other name:

  ```nox
  export { options }
  options := std.Options{
      .console = uart_write&,
      .panic = blink_and_halt&,
      .interrupts = .{ .SysTick = tick& },
  };

  uart_write := proc(bytes: *[]u8) { ... };     // sends them, to a serial port say
  blink_and_halt := proc(message: std.Format, location: *str) -> builtin.Never { ... };
  tick := proc() { ... };                       // every SysTick interrupt
  ```

  `.interrupts` names the handlers of a Cortex-M's exceptions, by their
  CMSIS names without `_Handler` (`NMI`, `HardFault`, `MemManage`,
  `BusFault`, `UsageFault`, `SVC`, `DebugMon`, `PendSV`, `SysTick`); a
  misspelled one is a compile error, and on other targets there are none
  to name. The chip's own interrupts (`USART1`, `TIM2`...) come from its
  package, which the root file exports as `chip`; `tools/svd2nox.nox`
  writes one from the chip's SVD file (the XML that vendors publish):

  ```nox
  export { options, chip }
  chip := import("stm32f411.nox");     // nox run tools/svd2nox.nox -- STM32F411.svd
  options := std.Options{ .interrupts = .{ .USART1 = received&, .SysTick = tick& } };
  ```

  An interrupt left out waits forever; enabling it in the NVIC is the
  program's job (tests/freestanding/chip_irq.nox runs a timer's).

  The package has the chip's registers too, typed: each peripheral is a
  pointer constant to a `struct.ordered` of its registers at their
  offsets, a register with fields a `struct.packed` whose fields start
  at the register's reset value (a 1-bit field is a `bool`), a register
  without fields a number:

  ```nox
  chip.TIM2*.ARR = 999;                              // a number
  chip.TIM2*.CR1.CEN = true;                         // a field: read, changed, written
  chip.TIM2*.CR1 = .{ .CEN = true, .URS = true };    // all of it, the rest at its reset value
  while !chip.USART2*.SR.TXE { }
  ```

  A register is always read and written whole, never a byte at a time
  (language.md, Types: volatile pointers), and a misspelled register or field is a
  compile error. Registers at the same address (one read, one written:
  `INTSTATUS` and `INTCLEAR`) share it through a `using` `union.raw`, so
  both names work; `dim` registers are arrays (`CCR[%s]` gives `CCR: [4]u32`)
  or numbered (`CCR%s` gives `CCR1`, `CCR2`...), clusters are structs of
  their own, and a peripheral `derivedFrom` another (`TIMER1`) has the
  other's type. Packages written from the STM32F411, nRF52840 and RP2040
  SVD files put all their registers (3,365) where the SVD says;
  tests/freestanding/registers.nox prints through the UART and runs the
  timer with them. Writing one field reads the register and writes all
  of it back. Where the SVD file says a field changes when written as 1
  (`modifiedWriteValues`: oneToClear, oneToSet, oneToToggle; status
  flags), the register's type says so, `struct.packed.ones_clear(0xC)`,
  and a field write writes those bits as 0: `chip.UART0*.STATE.TXOVERRUN
  = true` clears that flag alone, `chip.UART0*.CTRL.TXEN = true` none.
  Not covered (safety.md, U13): fields that change when written as 0
  (zeroToClear and the like, STM32's `rc_w0` flags), which a field write
  writes back as read, so a flag set between the read and the write is
  cleared; reads that change the register (`readAction`); and an
  interrupt writing the register between the read and the write.

  Without `-T`, the build writes the linker script itself when it knows
  where flash and RAM are: from the chip package (`nox run tools/svd2nox.nox --
  CHIP.svd --flash 0x08000000:512K --ram 0x20000000:128K`, from the
  datasheet, since SVD files don't say) or from `options.memory`, which
  wins (`.memory = .{ .flash = .{ .origin = 0x0800_0000, .size = 512 *
  1024 }, .ram = .{ .origin = 0x2000_0000, .size = 128 * 1024 } }`). The
  script is that memory and lib/std/start/cortex_m.ld: the vector table
  first, then code and constants in flash. The statics go at the top of
  RAM: `.data` and `.ramfunc` code (copied at reset, so
  `proc.linksection(".ramfunc")` runs from RAM), `.bss` (zeroed at
  reset) and `.noinit` (left as it is: RAM that keeps its value across a
  reset, for `= undefined` statics). The stack starts right below them
  and grows down toward the start of RAM, as flip-link arranges it for
  Rust: a stack that runs out goes past the start of RAM, which faults
  on most chips (a HardFault, or a lockup when the handler has no stack
  left either), instead of writing over the statics (safety.md, U9).
  QEMU's boards ignore writes there, so they don't show the fault. Put a
  buffer or a procedure where the linker script says with
  `linksection(...)` (language.md, "Linker sections"); a section in RAM
  of another name needs a linker script of the program's own (`-T`):
  with the written one, the link fails saying it "will not fit in region
  'RAM'".

  `.panic` is what `std.panic` and every failed check call; the default,
  `std.default_panic`, prints the message to the console (when there is
  one) and traps. `.console` is where `print`, `println`, `eprint` and
  `eprintln` write, in pieces of up to 256 bytes; without one, printing
  is a compile error (`printing needs a console`). Both are left out to
  keep the target's default.

  On a chip short of flash, `.checks = .trap` keeps the checks of a
  `safe` build but drops their text: a failed check is a trap instruction
  (a HardFault on a Cortex-M), its place found from the address with a
  debugger, and `.panic` isn't called (`std.panic` still calls it). In
  tests/freestanding/floats.nox that takes the build from 52 KB to 43 KB
  (`-O small`, without checks: 30 KB); the location strings of error
  return traces stay. A program that doesn't import `std` gets the
  C hook `nox_rt_panic(msg, len, location)` instead (it traps; a program
  can define it). Formatting and parsing numbers, floats included, are
  plain Nox, as are `std.heap.FixedBufferAllocator`, `ArenaAllocator` on
  top of it, containers, sorting and hashing; what needs the C library
  (`std.heap.c_allocator`, files, processes, threads) is a compile error
  that names the C function (`'malloc' is from the C library`), and so
  is `std.heap.allocator`, which needs an OS's pages.
  `static.thread` variables are plain statics, `u128` and `i128` are C's
  `_BitInt(128)` on 32-bit processors where the C compiler has it (Clang)
  and two 64-bit halves where it hasn't (GCC), and memcpy, memmove, memset and memcmp come with the program. `run` and
  `test` need an OS; `tests/freestanding/` runs on QEMU's mps2-an385
  board (semihost.c prints through QEMU).
- **WebAssembly**: `wasm32-wasi` builds a WASI (preview 1) program, which
  `wasmtime` runs (`nox run` and `nox test` give it the working directory
  and the temporary one). Nox makes the module itself, without Clang or
  wasi-libc: files, clocks, the arguments and the environment are the
  host's calls (`lib/std/os/wasi.nox`). The compiler itself is built for
  it in 3.1 s with `-O small` (46 s through Clang), `examples/hello.nox`
  is 8.4 KB (20). A program that reaches a function or variable of C's is
  made by Clang and linked with wasi-libc, as is one with C files, `-l`,
  assembly or `--backend c`. WASI has no
  threads, processes, sockets or stack switching: `Thread.spawn`,
  `Mutex`, `process.spawn`, `net.connect` and `Stream.Evented` are
  compile errors there, and a `Stream` answers `.unsupported` for them.
  `wasm32-freestanding` builds a module for a page, or any other host,
  without a C library:

  ```sh
  nox build app.nox --target wasm32-freestanding -O small -o app.wasm
  ```

  Nox makes the module itself, without Clang, in a fraction of the time (a
  page made with the `ui` library: 0.2 s from nothing in any mode, 0.05 s
  after an edit; `-O small` through Clang takes 4.9 s each time). A debug
  build has its debug information (DWARF, for a browser's debugger); all
  but `-O small` have the names of the procedures. Optimized, a program is
  a little smaller than through Clang and runs about as fast. A program
  with assembly goes through Clang, as does one with `--backend c`, or
  with a `--cflag` for Clang's optimizer (`-msimd128`: nox itself writes
  no vectors).

  The host calls its export `main`, which runs `main` and returns its
  exit code; procedures it exports (`extern step := proc(dt: f64) { ... }`)
  are exports too, and `extern "env" draw: proc(x: f32, y: f32);` is an
  import of the host's (language.md, "WebAssembly without WASI").
  lib/js/nox.js loads the module in a page and gives it the imports std
  uses (the module "nox"):

  ```js
  import { load } from "./nox.js";
  const program = await load(fetch("app.wasm"), { env: { draw(x, y) { ... } } });
  program.main();
  ```

  `print` goes to `console.log` a line at a time, and so does the error
  `main` returned, and a panic's message, before the program stops on a trap
  (a `WebAssembly.RuntimeError`);
  `Stream.now` reads the page's clock and `std.random` its
  `crypto.getRandomValues`. A program waits (`s.sleep`, `s.wait_while`,
  a library's wait for a promise, such as a GPU's answer) by suspending,
  through JavaScript Promise Integration (JSPI: Chrome 137, Firefox 153,
  Safari 27, node 24), and the page runs meanwhile. It may only when the
  page called it through `program.suspending` (a promise of the result,
  one such call at a time); called through `program.exports`, `sleep`
  watches the clock, holding the page, and any other wait is a panic:

  ```js
  await program.runMain();                    // main, allowed to wait
  await program.suspending.frame(dt);         // an export, allowed to wait
  program.wake(address);                      // after the page's own code
                                              // wrote a word a wait watches
  ```

  Under node, `node nox.js app.wasm` runs it (through `suspending` where
  node has JSPI), which is what `nox run` does. Memory
  comes from `std.heap.wasm_allocator` (`memory.grow`); files are
  `.unsupported`. The stack is 1 MB, first in memory, so that overflowing
  it traps. `examples/hello.nox` is 3.2 KB with `-O small`.

  **JavaScript glue.** `--js app.js` also writes a JavaScript module from
  the program's `extern "module"` imports and its exports, so that the
  page's functions take and give JavaScript's own values (std.js has
  the Nox side):

  ```nox
  js := std.js;
  extern "dom" query: proc(selector: *str) -> ?js.Object;
  extern "dom" set_text: proc(element: js.Object, text: *str);
  extern "net" fetch_text: proc.suspending(url: *str) -> js.Object;
  extern start := proc(title: js.Object) { ... };
  ```

  ```js
  import { load } from "./app.js";            // (nox.js beside it)
  const program = await load(fetch("app.wasm"), {
      dom: { query: (s) => document.querySelector(s), set_text: (e, t) => { e.textContent = t; } },
      net: { fetch_text: async (url) => (await fetch(url)).text() },
  });
  await program.suspending.start("Hello");
  ```

  What crosses: integers up to 32 bits and floats as numbers (64-bit
  integers as BigInt), `bool` as a boolean, pointers and `usize` as
  addresses, `js.Object` as the JavaScript value itself (`?js.Object`:
  or null), every `*[]u8` (`*str`) as a string decoded from UTF-8,
  `js.Bytes` as a Uint8Array over the bytes, a slice of other numbers as
  the typed array over them, a slice of anything else (structs,
  `js.Object`s) as an array of their values, and structs and optionals
  of these as objects with their fields (or null). A field that is a
  null optional is left out of the object, as JavaScript APIs such as
  WebGPU's want (`depthStencil` absent, not null). A union crosses as
  its variant's payload, or as the variant's name when it has none:
  `.{ .sampler = s }` as `s`'s value, `.@"triangle-list"` as
  `"triangle-list"`; a union without payloads also comes back from
  JavaScript by name (another string is a TypeError). An import returns numbers, bool,
  `js.Object` and structs or optionals of those; an export takes and
  returns numbers, bool and `js.Object` (a value given to an export is
  a new handle in nox.js's table, which the program `drop()`s). The
  glue keeps the page's values in that table (`Objects`): the program
  holds their numbers, `o.drop()` frees one, `o.text(a)` copies
  `String(value)` into its memory. A `proc.suspending` import's
  function returns a promise, and the program waits for it (JSPI): it
  is called from an export run through `program.suspending`. `load`
  fails when a function the program imports isn't given.
- **GPU**: a program reaches the GPU through a graphics API's C header,
  as C does; the shaders are the API's own language, compiled by it while
  the program runs, or kernels written in Nox, which the compiler turns
  into WGSL ([GPU kernels](language.md#gpu-kernels)). `examples/gpu/compute.nox` runs a compute shader
  written in WGSL (`compute.wgsl`, read with `builtin.read_file`) through
  WebGPU, with wgpu-native (on Vulkan, Metal or Direct3D 12):

  ```sh
  nox run --cflag -I$WGPU/include -l wgpu_native --cflag -L$WGPU/lib \
      --cflag -Wl,-rpath,$WGPU/lib examples/gpu/compute.nox
  ```

  Its callbacks are `proc.callconv(.C)` procedures. Vulkan's `vulkan.h`
  imports the same way (`-l vulkan`; its shaders are SPIR-V, compiled
  beforehand), and so should CUDA's driver API (kernels as PTX).
  `tests/run.nox` runs the example when `NOX_WGPU` names an unpacked
  release of wgpu-native.
- `run` and `test` run a program built for another target through an
  emulator from `grammar/backend.json` (`wine` for Windows, `qemu-aarch64`
  and others for Linux on other CPUs, with the cross toolchain's C library
  as `-L` when it is installed, `wasmtime` for WASI, `node` for
  wasm32-freestanding, `run` only); the machine itself
  runs what it can (32-bit x86 on x86_64, Intel macOS programs on Apple
  silicon).
- `builtin.target`, a namespace of compile-time constants, describes it: `.os` (`.linux`,
  `.windows`, `.macos`, `.freebsd`, `.wasi`, `.freestanding`, `.other`),
  `.arch` (`.x86_64`, `.x86`, `.aarch64`, `.arm`, `.riscv64`, `.riscv32`,
  `.wasm32`, `.other`), `.endian` (`.little`, `.big`), `.pointer_bits`
  and `.cpu`, the `str` of `--cpu` (`"cortex-m4"`; `""` when none).
  Conditions on it are known at compile time, so only the branch for the
  target is compiled: `if builtin.target.os == .windows { ... }`.
- **Warnings** don't stop the build; `nox` prints them, and editors show
  them:
  - a value thrown away: `f();` where `f` returns something (`_ = f();`
    discards it on purpose);
  - a local declared but never used, and an import never used (a name
    starting with `_` is exempt). Decided on the source, like Zig's, so a
    name used only in some instances of a generic, or only for some
    targets, counts as used;
  - a top-level declaration that the file neither exports nor uses (a
    method `T.f := ...` counts as a use of `T`; `main`, tests, `extern`
    declarations and names starting with `_` are exempt);
  - a local declared again (shadowed) before its value was ever read:
    `x := 1; x := 2;` (`x := x + 1` reads it, so it is fine);
  - unreachable code: a statement after `return`, `break`, `continue` or a
    call that never returns;
  - in a procedure or closure of the program that takes a `Stream`
    (compiler/purple.nox): a call that blocks the thread, i.e. a C
    function that waits (sleeping, reading, connecting, joining a thread,
    waiting on a condition or a process; writing isn't counted), or
    `std.io.read_line`/`prompt`/`Thread.join`, or std.os.linux's procedure
    of a waiting C function's name (`read`, `wait4`: a program without the
    C library), or a procedure that calls one, followed
    through direct calls into the library and shown as a chain
    (`helper -> Thread.join`); a lock (`Mutex`,
    `SpinLock`, C's) still held at a call that waits through a Stream
    (its vtable's operations other than `now`, `canceled`, `done`,
    `alloc`, `free`), given back by a `defer` only when its block ends,
    the most held after an `if` or a `switch`; and `Stream.blocking()`.
    Calls through pointers aren't followed, nor procedures taking a
    Stream (each is checked on its own; the library's are trusted);
  - `(*mut T).from(p)` where `p` is a `volatile` pointer and `T`'s isn't:
    accesses through the result may be merged, reordered or removed
    (`(*mut T).from(usize.from(p))`, through the address, says it is
    meant);
  - Dekker's mistake (compiler/orders.nox): an atomic store to one
    variable, then a load of another, without `.seq_cst` on both or a
    `builtin.fence(.seq_cst)` between, when the program also has the
    mirror pair (a store to the second, then a load of the first). Each
    load may come before its store, so both sides can see the old
    values. Through `std.atomic.Value` or `builtin.atomic_*`; variables
    are told apart by name (`flag`, `this.mine`), array items aren't
    followed.

  The warnings decided on the source alone (unused names, a local
  declared again, a type's own name) are for the program's own files,
  packages included: the library's (`lib/`) are kept free of them by its
  tests, and not read again on every build.
- C, assembly and object files given after the Nox file (`.c`, `.s`, `.S`,
  `.o`, `.a`) are compiled and linked in, and `-l NAME` links a C library
  (`nox build main.nox glue.c -l SDL2`).

## Programs

A `build.nox` beside a program, or in a folder above it, says how the
project is built. The compiler reads it as written and never runs it. A
project of one file and no packages needs none. `programs` names what the
project makes, with the options each is built with:

```nox
programs := .{
    .orbits = .{ .main = "src/main.nox" },
    .kernel = .{
        .main = "src/kernel.nox",
        .target = "x86_64-freestanding",
        .linker_script = "src/kernel.ld",
        .cflags = "-mno-red-zone",
        .out = "build/kernel.elf",
    },
};
```

`nox build kernel`, `nox run orbits`, `nox test orbits` and `nox check
kernel` then work from any folder of the project: the name stands for its
`.main` and its options. `nox build` alone builds every program, and says at
the end which it couldn't. Options on the command line are added to those
of `build.nox` and win over them (`nox build orbits -O fast`). A file still
works as it did (`nox build src/main.nox`): it takes nothing from
`programs`.

A program is `.main` and any of these, each the option of the same meaning:

| Setting | Option | |
|---|---|---|
| `.target` | `--target` | |
| `.cpu` | `--cpu` | |
| `.mode` | `-O` | not for `nox test`, whose tests are run with every check |
| `.linker_script` | `-T` | |
| `.cflags` | `--cflag` | a string or a list of them |
| `.link` | `-l` | a string or a list |
| `.files` | C, assembly and object files to link | a string or a list |
| `.library` | `"static"`: `--lib`, `"shared"`: `--shared` | only for `nox build` |
| `.out` | `-o` | only for `nox build`; the folder is made. Without it: the program's name, beside `build.nox` |
| `.js` | `--js` | only for `nox build` |

There are no conditions and no variables in the list: a program for two
systems is two programs, or one built with `--target`.

## Steps

A **step** is a Nox program that makes files of the project from others: a
table from a data file, a page from templates, packed images. `build.nox`
says which program and what it makes:

```nox
steps := .{
    .planets = .{ .run = "tools/planets.nox", .makes = "src/planets.nox" },
};
```

`tools/planets.nox` is an ordinary program (`nox run tools/planets.nox` runs
it by itself), and nothing about it is special: it reads files and writes
others with `std.fs`, and what it can do, the language can.

A build runs a step when it comes to a file the step makes and something
isn't what it was when the step last ran: the step's program, its `.args`,
a file it read, or the file it made. All are compared by content, so
touching a file runs nothing. The build says so (`step planets:
tools/planets.nox`), and a step that fails stops it. A step whose files
nothing in the program reads doesn't run. A project without steps is built
in the same time as before.

What a step reads need not be listed: the standard library notes every file
that the step's program opens, every folder it lists and every environment
variable it asks for. It can't see everything, and then the step stops with an error
that says what to write in `.reads`, files or folders:

- a step that **starts another program** (`std.process`) names what that one
  reads (`.reads = []` if it's nothing);
- a step that reads what **another step or a program makes** names it, so
  that the other comes first;
- a step that reads files through a **C library** has to name them. This is
  the one case that no error tells you of.

The settings of a step:

| Setting | |
|---|---|
| `.run` | the Nox program, from the project's folder. It runs there too, whatever folder the build was started in. |
| `.args` | its arguments, a string or a list |
| `.makes` | the files it writes, or folders that it fills: a string or a list. They are in the project's folder, and each has one maker. |
| `.reads` | what the library can't see that it reads (above) |
| `.by_hand` | `true`: no build runs it, only `nox step NAME`. For a step that needs the network, a device or a file of your computer. |

A step that a build runs has no terminal input and can't use the network
through `std`: what it would download belongs in `deps`, where it has a hash.
It isn't told the target or the mode of the build, so what it makes is the
same for all of them; a program that wants two tables makes both and picks
one with an `if` on `builtin.target`. `builtin.is_step()` is true in a
program that runs as a step.

What a step makes is written into the project like any file. Keep it in git
if others are to build the project without running the step, or if it's
good to see its changes in a review; leave it out if it's large and quickly
made. For files in git, `nox step --check` in CI runs the steps again
and fails when one makes something else than what is there. `nox step` alone
lists the steps and whether each is up to date, and `nox step NAME` runs
one now, up to date or not.

**Only your own steps run.** The steps of a package that you import never
do, and no option makes them: a package must come with the files its steps
make (`nox step --check` in the package's CI makes sure of that), and an
error says so if one is missing. A package can offer a tool for your
own list: with `shaders` in `deps`, `.run = "shaders/tools/pack.nox"` runs
that file of it, because you wrote so. Nor do `nox check`, `nox fetch` and
the editor run any step: where a made file is missing, their error names
the step that makes it.

A program that another reads (`.reads` of a step, or `builtin.read_file` of
its `.out`) is built first in the same way: a kernel that carries a user
program, a server that carries a page. Two steps, or programs, that need
each other are an error. When two builds of a project run at
once, one waits while the other runs a step.

## Packages

A program imports a package by a bare name, `gpu := import("gpu");`,
and the nearest `build.nox` above the importing file says what that name
is, in a constant `deps` (read by the compiler as written, never run):

```nox
nox_version := "0.1.0-dev.2";
deps := .{
    .gpu = .{ .url = "https://example.org/gpu-0.1.tar.gz", .hash = "sha256-9f2c...", .strip = 1 },
    .shapes = .{ .path = "../shapes" },
    .sdl = .{
        .include = "include",
        .lib = "lib",
        .link = "SDL3",
        .targets = .{
            .@"x86_64-linux" = .{ .url = "https://example.org/sdl-linux.tar.gz", .hash = "sha256-..." },
            .@"x86_64-windows" = .{ .url = "https://example.org/sdl-windows.zip", .hash = "sha256-..." },
        },
    },
};
```

`nox_version`, when it is there, is the oldest Nox the project builds
with, as Zig's `minimum_zig_version` or Cargo's `rust-version`: a
compiler older than it stops (`nox build`, `run`, `check`, `fetch`, and
the editor on `build.nox`) with an error that names the compiler and its
version (`nox version`), so an out-of-date `nox` doesn't fail in
stranger ways. A version is `MAJOR.MINOR.PATCH`, with a pre-release
after a `-` (`0.1.0-dev.2`), ordered as semantic versions are; between
releases, the number after `dev.` in `compiler/version.nox` goes up when
a change is one that projects may need. The `build.nox` of a package is
checked the same way.

A path with `.nox` or a `/` stays a file next to the importer, as
before. Each dependency is one of:

- `.url` and `.hash`: a `.tar`, `.tar.gz` or `.zip`, checked against
  its SHA-256 (`"sha256-"` and 64 hex digits) and unpacked once into the
  cache (`p/HASH` in the compiler's cache folder, see Commands), where
  every project shares it. `.strip = 1` drops the one folder a release
  archive puts everything in. There is no lock file: the hash in
  `build.nox` is the lock, and a download whose bytes differ stops the
  build. Builds that run at the same time may fetch the same package.
- `.path`: a folder, relative to `build.nox` (for work on a package
  beside the program).
- `.targets`: one `.url`/`.hash` (and `.strip`) per target, for a native
  library built for each system. The build takes the one for its
  `--target` (the host by default). For a target that isn't listed
  nothing is fetched or linked, and importing the package by name is
  an error; a page that never touches the native library builds fine.

`import("NAME")` loads `NAME.nox` in the package's folder, or `.root =
"FILE.nox"`, and `import("NAME/PATH.nox")` loads another file of it
(`import("media/image.nox")`): a path whose first folder is a name in
`deps` is in that package. A folder of the same name next to the
importing file makes that an error (rename one), so a path never means
two things. A package's own files import each other by path, and its
own `build.nox`, if it has one, names its packages. When two `build.nox`
files take one package from different places, the program has it twice,
and the types of one copy aren't those of the other: where the two meet,
the error says which `build.nox` takes which. For a native
library, `.include` (folders for `import("x.h")` and C files, `-I`),
`.lib` (folders of its libraries, `-L`, and the run-time search path on
Linux and macOS) and `.link` (libraries to link, `-l`) take a string or
a list of strings, relative to the package's folder.

`build`, `run`, `test`, `check` and the other commands that compile
download what is missing before they start (`fetching NAME: URL`), and
only what the program uses: a package when one of the program's files
imports it, and a native library (one with `.include`, `.lib` or `.link`)
when a file below its `build.nox` is in the program. So a library may
name a package that only one of its files needs, and a program that
doesn't import that file neither downloads nor links it.
When the network is away (no address for the host, a connection refused or
broken off) or the server busy or out of order (429, 500, 502, 503, 504), it
is asked again after one second and after three more.
`check` and `audit` go on when that fails, as the language server does:
a `build.nox` that can't be read is an error in it (`nox check
build.nox`) and where its packages are imported.
`nox fetch` downloads all that `build.nox` names, used or not, without
building (`--target T` for another system), and `nox fetch --save NAME URL` downloads URL, works out its
hash and whether it has one top folder, and writes the entry into
`build.nox` (creating the file if there is none); for a name already
there it replaces the URL and the hash. With `--target T` it writes the
download into the entry's `.targets`. Downloads go through
`HTTPS_PROXY`/`HTTP_PROXY` like `std.http.Client`'s. Archives are
unpacked by `std.archive`: paths with `..` or absolute paths are refused,
and links become copies of their target.

Beside its `build.nox` a package may have a `guesses.nox`: what the
compiler answers to a name that the package doesn't have, such as the one
another language's library has for the same thing
([Names that people guess](libraries.md#names-that-people-guess)).

What a library for others should have, and the tool that checks it, are in
[What a Nox library promises](libraries.md).

## Editors

**The language server.** `bin/nox lsp` speaks the Language Server
Protocol over standard input and output, so any editor with an LSP client
can use it. It gives errors and warnings as you type: the same ones,
at the same lines, as `nox check FILE` prints for that file (the errors
of a file it imports are shown on the first line, with their place; that
file's warnings show when it is open). A `build.nox` is read as what it is
by both, so `deps`, `programs` and `steps` are never "unused", and a program
or a step whose file isn't there is an error. Semantic highlighting, go to definition,
references, hover (types and compile-time values), outline, completion,
rename, formatting, signature help inside a call, quick fixes for the
explicit `&`, `mut&` and `*` Nox asks for (and `_` for an unused name),
symbol search across the workspace, call hierarchy and Run/Test code
lenses. One process lives as long as the editor and checks each version of
a file once, after a short pause in typing (0.05 s, up to 0.4 s for a
program that takes longer to check); it looks again only at what changed,
as `nox check` does. An editor sends it only what was typed, and gets only
the colors that changed (`semanticTokens/full/delta`). The check is `nox check`'s, and
hover and go to definition ask it what each name stands for (past aliases,
with the values known at compile time), falling back on a name resolution
that works on any text where the check didn't go (a generic never used, a
line that doesn't parse). Build `bin/nox` first (`sh
bootstrap/build.sh`); it finds `lib/` next to itself, so any working
folder will do. After `bin/nox install`, plain `nox` works in place of
the paths below. For files with the `.nox` extension:

- **Neovim** (0.11+): `vim.lsp.config('nox', { cmd = {
  '/path/to/nox/bin/nox', 'lsp' }, filetypes = { 'nox' } })`,
  `vim.lsp.enable('nox')`, and `vim.filetype.add({ extension = { nox = 'nox' } })`.
- **Helix** (`languages.toml`): a `[language-server.nox]` with
  `command = "/path/to/nox/bin/nox"`, `args = ["lsp"]`, and a `[[language]]`
  `name = "nox"` with `file-types = ["nox"]` and `language-servers = ["nox"]`.
- **Kate**: in the LSP Client's user server settings, `"nox": { "command":
  ["/path/to/nox/bin/nox", "lsp"], "highlightingModeRegex": "^Nox$" }`
  (the syntax file is in `editors/kate`).
- **Zed** and others: the same command, for `*.nox`.

**Tree-sitter.** [tree-sitter-nox](https://github.com/Neperion/tree-sitter-nox)
is a tree-sitter grammar (with highlight, fold and indent queries) for
editors that highlight with tree-sitter: Neovim, Helix, Zed. It lives in
its own repository; see its README.

**VS Code**: install **Nox for VS Code** (`neperion.nox-vscode`) from the
Extensions view. To work on the extension itself, run
`bin/nox run tools/editors.nox -- --install` from a checkout instead (and
after changes to the extension or the grammar), then **Developer: Reload
Window**; keep only one of the two installed. The extension is a client of the language server (everything
above), plus the TextMate grammar, snippets (`main`, `proc`, `struct`,
`test`, `for`, ...), Nox code blocks in the Markdown preview and the
`$nox` problem matcher. **Run** and **Debug** appear above `main`, **Run
test** above each test (setting `nox.codeLens`). The checkout install also creates
`.vscode/tasks.json`: **Ctrl+Shift+B** runs the open file, and other tasks
run its tests or show its C code. Compile errors appear in the Problems
panel.

**Debugging.** Debug builds (`-O debug`, the default) put `#line`
directives in the C, so a debugger shows and steps through the Nox source:
`gdb ./program`, then `break main.nox:12`, `next`, `step`, `bt` (the
standard library's lines included). Locals and parameters keep their Nox
names in C (with a `_2` where C reserves the name, like `int` or `errno`,
or it is taken); procedures are C functions named `f_<name>`. A debug
build through the native code generator carries the same in its own debug
information (DWARF 5): the Nox lines of its machine code, each
procedure's parameters and locals by their Nox names (`_2`, `_3` for a
name used again), with the C backend's types, so `info locals`, `print`,
the arguments in `bt` and `finish`'s returned value show what they show
for C, and only the procedure's own variables are listed (no
temporaries). That is the default for debug builds on x86-64 Linux.
`lib/gdb/nox-gdb.py` makes gdb show values as Nox writes them: a string
as its text, a slice or an array as its items, `?T` as `null` or its
value, a union as `.variant = payload`, a tuple as `(a, b)`, and
procedures by their Nox names in `bt`. A debug build for Linux (or
another ELF system) names that file in its `.debug_gdb_scripts` section,
so gdb loads it once allowed to: add `add-auto-load-safe-path
/path/to/nox/lib/gdb` to `~/.config/gdb/gdbinit` (gdb prints the line to
add the first time). Elsewhere, `source /path/to/nox/lib/gdb/nox-gdb.py`.
Without it, a union's tag still shows its variant (`tag =
U_Shape_12_circle`).
In VS Code, **Debug** builds the file and starts gdb through Microsoft's
C/C++ extension; breakpoints can be set in `.nox` files. On Windows, gdb
comes with MSYS2: `pacman -S mingw-w64-ucrt-x86_64-gdb` (setting `nox.gdb`
for its path if it isn't on the `PATH`).
