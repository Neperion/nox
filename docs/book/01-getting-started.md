# 1. Getting started

Nox is a low-level language: you decide where every byte lives, nothing
runs behind your back (no garbage collector, no hidden allocation, no
exceptions), and a program compiles to a native executable. It borrows a
lot from Zig, some from Rust, and keeps a few ideas of its own that this
book will point out as they come.

The compiler, `nox`, is written in Nox. For the common systems (Linux,
Windows, macOS on Apple silicon, WebAssembly) it makes the machine code
itself; for every other it writes C, which gcc or clang then compiles. So
a Nox program can run wherever C does. It also reads C's headers, so
calling C is easy (chapter 17).

## Installing

You need a C compiler, gcc or clang, and nothing else. On Windows,
install MSYS2, run
`pacman -S mingw-w64-ucrt-x86_64-gcc` in its terminal, and put
`C:\msys64\ucrt64\bin` on your `PATH` (nox also finds it in `C:\msys64`
when it isn't). Then, from the repository's root, build the compiler
once and run the first example:

```sh
sh bootstrap/build.sh
bin/nox run examples/hello.nox
```

On Windows, `bootstrap\build.cmd` does the same from a Command Prompt or
PowerShell (`sh bootstrap/build.sh` works in an MSYS2 terminal too).

The build compiles the compiler from C (a copy of it kept in
`bootstrap/seed/`), then has it compile itself from its Nox sources,
`compiler/`, into `bin/nox` (`bin\nox.exe` on Windows). The standard
library, also written in Nox, is in `lib/`; `bin/nox` finds it there from
any folder. The examples below write `bin/nox`; `bin/nox install` puts
`nox` on your `PATH`, and then `nox` is enough, in any folder. `nox init
hello` starts a program of your own in a new folder, `hello`.

## Hello, world

```nox
std := import("std.nox");

main := proc() {
    std.println("Hello, world!");
};
```

```output
Hello, world!
```

Three things are already worth noticing.

- **Everything is a declaration.** `std := import("std.nox")` declares a
  name, `std`, whose value is the standard library. `main := proc() {...}`
  declares a name, `main`, whose value is a procedure. There is no special
  syntax for functions, types or modules: a name, `:=`, and a value. The
  next chapter explains the `:`.
- **`import` is a procedure** that the compiler runs. It takes a file name
  and returns its contents as a *namespace*, a value holding the file's
  public names. `std.println` is the `println` of that namespace.
- **Every declaration ends with `;`**, even when its value ends with a
  brace, as `main` does. The brace closes the procedure (an expression);
  the `;` closes the declaration.

Put the program in a file, `hello.nox`, and run it:

```sh
bin/nox run hello.nox
```

`run` compiles to a temporary executable and runs it. `build` keeps the
executable instead:

```sh
bin/nox build hello.nox -o hello
./hello
```

## A program with a bit more in it

```nox
std := import("std.nox");

// The sum of the integers from 1 to n.
triangle := proc(n: u32) -> u32 {
    total: u32 = 0;
    for i: u32 in 1..=n {
        total += i;
    }
    return total;
};

main := proc() {
    sizes: [3]u32 = [1, 4, 10];
    for n: in sizes {
        std.println(f"triangle({n}) = {triangle(n)}");
    }
};
```

```output
triangle(1) = 1
triangle(4) = 10
triangle(10) = 55
```

`triangle` takes a `u32` (an unsigned 32-bit integer) and returns one.
`total: u32 = 0` declares a variable with an explicit type. `for i: u32
in 1..=n` counts from 1 to `n` included (`..=`); `1..n` would stop before
`n`. `sizes: [3]u32` is an array of three `u32`s, and `for n: in sizes`
gives each in turn. And `f"..."` is a *format string*: each `{...}` inside it is an
expression whose value is printed in its place.

Comments start with `//` and run to the end of the line. There are no
block comments.

## Tests are part of the language

A procedure whose name starts with `test`, at the top level, is a test.
`nox test` runs them all:

```nox
std := import("std.nox");
using std.prelude;
using std.testing;

triangle := proc(n: u32) -> u32 {
    return n * (n + 1) / 2;
};

test_triangle := proc() -> Result(Error) {
    try expect(triangle(1) == 1);
    try expect_equal(triangle(10), 55);
    return .ok;
};
```

```sh
bin/nox test triangle.nox
test test_triangle ... ok
1 passed, 0 failed
```

Two lines bring names into scope: `using std.prelude;` makes the
everyday names of the standard library (`println`, `Result`, `Error`,
`List`, ...) usable without `std.` in front, and `using std.testing;`
does the same for the testing helpers (`expect`, `expect_equal`, ...).

A test returns a `Result(Error)`: either `.ok` or an error. `expect(c)`
gives an error when `c` is false, and `try` returns that error from the
test at once, which is how the test fails. Chapter 8 explains `Result`
and `try` properly; until then, read `try expect(...)` as "check that".

From now on most examples in this book are tests, because a test shows
what a piece of code does *and* checks that it really does.

## When the compiler says no

Nox catches a lot at compile time, and its errors point at the problem,
then explain it:

<!-- fragment -->
```nox
total: u8 = 300;
```

```text
error: value 300 does not fit in 'u8' (0..255)
```

<!-- fragment -->
```nox
x: i32;
std.println(x);
```

```text
error: 'x' is used before it is initialized
```

The compiler also *warns* about code that is legal but probably a mistake:
an unused variable, a value computed and thrown away, code after a
`return`. Warnings don't stop the build unless you ask
(`--warnings-as-errors`, chapter 18).

## The shape of a Nox file

A file is a list of declarations, in any order: a declaration can use a
name declared further down. The top-level declarations are constants,
fixed at compile time. A program is a file with a `main` procedure; a
library is a file with an `export { ... }` list of the names it shares
(chapter 14). A statement at the top level, outside any procedure, runs
*at compile time*: it's how a file checks things about itself.

```nox
std := import("std.nox");

main := proc() {
    std.println(GREETING);
};

GREETING := "declared after its use, and that's fine";
std.assert(GREETING.len > 10);           // checked while compiling
```

```output
declared after its use, and that's fine
```

## Trying things out

On the website, every complete program in this book has a ▶ button at
its top right. It runs the program in the playground: the compiler works
in your browser, checks your changes as you type, and runs them when you
press `Ctrl`+`Enter`. Changing a block and seeing what happens is the
fastest way to learn. (A program there has no threads, network or C
libraries.)

On your own machine, `playground/` is a scratch area: `nox run
playground/play.nox` watches a file and reruns it every time you save, and
`playground/starters/` holds small programs, each with suggestions for
breaking it on purpose.

## Exercises

1. Make the second program print the triangles of the numbers from 1 to 10
   using a range instead of the array `sizes`.
2. Write `test_square`, testing a `square := proc(x: i32) -> i32`. Make
   it fail on purpose and read what `nox test` prints.
3. Declare `x: u8 = 255;` in `main`, then `x += 1;`, and run it. What
   happens, and when (compile time or run time)? Chapter 3 explains.
