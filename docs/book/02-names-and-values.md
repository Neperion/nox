# 2. Names, values and types

This chapter is about the most common thing in any program: giving a
value a name. Nox has one rule for it, and the rest of the language keeps
to it, so it pays to learn it well.

## The `:` rule

**`:` declares. A name without `:` refers to something that exists.**

```nox
std := import("std.nox");
using std.prelude;
using std.testing;

test_declaring := proc() -> Result(Error) {
    a := 5;              // declares `a`, type inferred
    b: i64 = 5;          // declares `b`, type given
    c: u8;               // declares `c`, no value yet
    c = 7;               // assigns: `c` already exists
    a = a + 1;           // assigns
    try expect(a == 6 and b == 5 and c == 7);
    return .ok;
};
```

`a := 5` is short for `a: <type> = 5`, where the type is left for the
compiler to work out. Plain `=` never declares: assigning to a name that
doesn't exist is an error (`use of undeclared identifier 'y'`), which
catches typos that other languages silently turn into new variables.

The rule goes further than variables. Everywhere Nox introduces a name,
there is a `:`: a parameter `x: i32`, a struct field `x: f32`, a loop
variable `for i: in 0..10`, a captured value `if found? => v: { }`. And
everywhere a name is written *without* its `:`, it's an existing name
being assigned: `for i in 0..10` reuses an `i` declared earlier, and so
does `=> v`. You'll see both forms in later chapters; they always mean
the same thing.

## Constants and variables

Top-level declarations are **constants**: their values are fixed when the
program is compiled, and assigning to one is an error.

```nox
std := import("std.nox");
using std.prelude;
using std.testing;

DAYS_PER_WEEK := 7;
HOURS_PER_WEEK := DAYS_PER_WEEK * 24;       // computed by the compiler
static visits: u32 = 0;                     // a mutable global

visit := proc() -> u32 {
    visits += 1;
    return visits;
};

test_globals := proc() -> Result(Error) {
    try expect(HOURS_PER_WEEK == 168);
    _ = visit();
    try expect(visit() == 2);
    return .ok;
};
```

`static` makes a global you can change. It needs an initial value,
known at compile time like a constant's: nothing in Nox is set to zero
implicitly, and no code runs before `main`. The value costs nothing at
start-up: it is part of the program file, ready before any code runs.
Something only the running program knows (an argument, a file's
contents) is computed in `main` and stored then. A `static` inside a procedure is a variable that keeps its
value from one call to the next.

Inside a procedure, declarations are ordinary variables, except those
whose values only exist at compile time (a type, a procedure, a
namespace, a compile-time integer); those are constants too. Chapter 11
returns to them.

A name can be declared again in an inner block, hiding the outer one
there. In the same block it's allowed too (as in Rust), with a warning
when the first value was never read.

## Types you'll meet first

| Type | Values |
|---|---|
| `i8`, `i16`, `i32`, `i64`, `i128`, `u8` ... `u128` | signed and unsigned integers of that many bits; any width works (`u3`, `i24`) |
| `isize`, `usize` | integers as wide as a pointer; sizes and indices are `usize` |
| `f32`, `f64` | floating-point numbers |
| `bool` | `true`, `false` |
| `()` | the unit type, with one value; what a procedure returning nothing returns |
| `*str` | a string (chapter 6 explains the `*`) |

Every value has a type, and `x.type` gives it, at compile time:

```nox
std := import("std.nox");
using std.prelude;
using std.testing;

test_types := proc() -> Result(Error) {
    flag := true;
    name := "Nox"&;
    try expect(flag.type == bool and name.type == *str);
    try expect(u16.bits == 16 and u16.max == 65535 and i8.min == -128);
    try expect(f"{u16.size} bytes"&.eq("2 bytes"&));
    return .ok;
};
```

Types are values too (of type `type`), which is why `u16.max` and
`x.type == bool` are ordinary expressions. Chapter 11 makes a lot of
this.

## Inference

When a variable is declared without a type, the compiler looks at how it
is *used* before deciding, as Rust does:

```nox
std := import("std.nox");
using std.prelude;
using std.testing;

half := proc(x: u16) -> u16 { return x / 2 };

test_inference := proc() -> Result(Error) {
    n := 40;
    _ = half(n);                 // n is passed as a u16: n is a u16
    try expect(n.type == u16);
    count := 0;
    count += 1;                  // nothing says more: i32
    try expect(count.type == i32);
    ratio := 0.25;               // floats default to f64
    try expect(ratio.type == f64);
    later:;                      // the type of the first value assigned
    later = n;
    try expect(later.type == u16);
    return .ok;
};
```

Two variables that meet (one assigned to the other, or both in one
addition) share their type. When nothing decides, an integer is an `i32`
and a float an `f64`. `name:;` declares a variable whose type comes from
its first assignment. A literal that doesn't fit the type it gets is a
compile error.

## Undefined until assigned

`x: T;` declares a variable without a value. Its memory holds whatever
was there before, so reading it before writing it would be a bug, and the
compiler refuses to compile such a read, on every path through the code:

```nox
std := import("std.nox");
using std.prelude;
using std.testing;

sign := proc(x: i32) -> i8 {
    s: i8;
    if x < 0 {
        s = -1;
    } else if x == 0 {
        s = 0;
    } else {
        s = 1;
    }
    return s;                    // assigned on every path: fine
};

test_sign := proc() -> Result(Error) {
    try expect(sign(-5) == -1 and sign(0) == 0 and sign(9) == 1);
    return .ok;
};
```

Remove the `else` branch and the `return s;` line stops compiling:
`'s' is used before it is initialized`.

`x: T = undefined;` says the same thing more loudly. `undefined` is a
keyword, not a value: it can only be assigned, never read, and assigning
it says "this variable holds nothing usable from here on". That is useful
later too: after `x = undefined;` the compiler treats `x` as if it had
never been assigned. Chapter 9 shows where that shines (memory that has
been freed), and how `debug` builds fill undefined memory with `0xAA`
bytes so that a mistake the compiler can't see is obvious at run time.

The check has one deliberate blind spot: writing a single element or
field (`buffer[0] = 1`) counts as initializing the whole variable, so that
filling an array in a loop compiles. `std.mem.zeroes(T)` gives a value of
any type with every byte zero, when that's what you want.

## The sink `_`

`_` is a name that always exists and that you can only assign to. It
throws a value away on purpose:

```nox
std := import("std.nox");
using std.prelude;
using std.testing;

twice := proc(x: i32) -> i32 { return x * 2 };

test_sink := proc() -> Result(Error) {
    _ = twice(4);                // the result is not needed
    (first:, _) = (1, 2);        // keep one item of a pair
    try expect(first == 1);
    return .ok;
};
```

Without `_ =`, calling `twice(4);` alone gives a warning: a value
computed and dropped is usually a mistake. Since `_` exists already, it's
never declared: `_ := ...` is an error. A variable whose name starts with
`_` (`_unused`) is ordinary, but the compiler won't warn when it is never
read.

## Destructuring

A tuple, an array or a struct can be taken apart into several names at
once: `(a:, b:) = pair;` declares `a` and `b`; `(a, b) = pair;` assigns
existing ones, so swapping two variables is one line:

```nox
std := import("std.nox");
using std.prelude;
using std.testing;

test_swap := proc() -> Result(Error) {
    (x:, y:) = (1, 2);
    (x, y) = (y, x);
    try expect(x == 2 and y == 1);
    return .ok;
};
```

As in any declaration, a type can follow a name's `:`: `(a: u8, b: u8) =
(1, 2);` makes two `u8`s. Where the value has a type already, the written
one must be the same. Assigning also gives a value to names declared
without one: after `a: i32; b: i32; (a, b) = pair;` both are set.

## Names that aren't identifiers

Any text can be a name when written `@"like this"`. It's rarely needed;
it exists so that a C function or a field whose name is a Nox keyword can
still be named (`@"struct"`).

## Exercises

1. Declare `x := 300;` and pass it to a procedure taking a `u8`. Read the
   error. Then declare it as `x: u16 = 300;` and convert it with
   `u8.from(x)`. What happens at run time?
2. Write a procedure `max3(a: i32, b: i32, c: i32) -> i32` that declares
   `best: i32;` without a value. Find a way of writing it that the
   compiler refuses, and one it accepts.
3. Use a `static` local to write `next_id := proc() -> u32` returning 1,
   2, 3, ... on successive calls.
