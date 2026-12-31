# 3. Numbers

Numbers are where a low-level language shows its character. Nox's is
strict: no value changes silently, an integer that overflows is a bug the
program reports, and every conversion that could lose something is
written out.

## Integer types

`iN` is a signed integer of `N` bits, `uN` an unsigned one, for any `N`
from 1 to 128: `u8`, `i32`, `u64` are the usual ones, but `u3` and `i24`
exist too, and behave exactly as their width says (a `u3` holds 0 to 7,
even though it is stored in a byte). `usize` and `isize` are as wide as a
pointer on the target; sizes, lengths and indices are `usize`.

Literals are written in decimal, hex, octal or binary, with `_` anywhere
between digits:

```nox
std := import("std.nox");
using std.prelude;
using std.testing;

test_literals := proc() -> Result(Error) {
    try expect(1_000_000 == 1000000);
    try expect(0xff == 255 and 0o17 == 15 and 0b1010 == 10);
    a: u8 = 'A';                               // a character's number, where one is wanted
    try expect(a == 65);
    try expect(u3.max == 7 and i24.min == -8388608);
    return .ok;
};
```

A literal on its own is a *compile-time integer*, of type `int`: exact,
as large as it needs to be, and turned into a real type when it meets
one. `x: u8 = 300;` doesn't compile, because 300 doesn't fit.

## Arithmetic

`+ - * / %` work as you'd expect between two values of the same type.
Integer division truncates toward zero, and `%` takes the sign of the
left operand, as in C: `-7 / 2` is `-3` and `-7 % 2` is `-1`.
`std.math.div_floor` and `std.math.modulo` round toward minus infinity
instead.

Bit operators: `&` (and), `|` (or), `^` (xor), `~` (not), `<<` and `>>`.
Compound assignments (`+=`, `<<=`, ...) exist for all of them.
Comparisons: `== != < > <= >=`. Logic, on `bool` only: `and`, `or`, `!`.
The precedence table is in the [language reference](../reference/language.md); when in doubt,
parenthesize.

### Operands must agree

```nox
std := import("std.nox");
using std.prelude;
using std.testing;

test_mixing := proc() -> Result(Error) {
    small: u8 = 200;
    big: u16 = 1000;
    sum := small + big;                   // u8 widens to u16
    try expect(sum == 1200 and sum.type == u16);
    signed: i32 = -5;
    try expect(signed + small == 195);    // u8 fits in i32: fine
    return .ok;
};
```

Two integers of different types meet in the type that the other one
converts into without loss. When neither does (`u32 + i32`: a `u32` can
hold values an `i32` can't, and the other way around), it's an error, and
you choose the conversion yourself.

## Overflow is a bug

What does `u8.from(255) + 1` give? In C, 0 (unsigned wrap) or undefined
behavior (signed). In Nox, it gives a panic:

```text
panic: integer overflow
    at counter.nox:4:7
```

That's deliberate. Most arithmetic is not *meant* to wrap around, so when
it does, it is a bug, and the earlier it is reported, the cheaper it is.
Overflow known at compile time doesn't compile at all. Division by zero
panics too, and so does a shift by the type's width or more (`x << 8` on
a `u8`); bits shifted out by a legal shift are simply lost.

The checks cost a little, which is why the `fast` and `small` build modes
(chapter 18) remove them. In those modes, breaking these rules is
*undefined behavior*, as in C and Zig: the optimizer is allowed to assume
it never happens.

### When you do want wrapping

Hashes, checksums and random number generators *want* arithmetic modulo
2^N. Nox has no special operators for that; each integer type has a
namespace per behaviour instead:

```nox
std := import("std.nox");
using std.prelude;
using std.testing;

// The FNV-1a hash: multiplication is meant to wrap around.
fnv1a := proc(bytes: *[]u8) -> u32 {
    h: u32 = 2166136261;
    using u32.wrapping;                   // add, sub, mul, neg: modulo 2^32
    for b: in bytes {
        h = mul(h ^ b*, 16777619);
    }
    return h;
};

test_modes := proc() -> Result(Error) {
    try expect(u8.wrapping.add(250, 10) == 4);      // modulo 256
    try expect(u8.saturating.add(250, 10) == 255);  // clamped to the range
    try expect(i8.saturating.sub(-100, 100) == -128);
    try expect(fnv1a("a"&) == 0xe40c292c);
    return .ok;
};
```

`T.wrapping` has `add sub mul neg`, `T.saturating` has `add sub mul shl`.
`using u32.wrapping;` makes `add`, `mul`, ... visible by their short names
until the end of the block, which keeps a formula readable.

### When overflow is an expected outcome

A third namespace, `T.checked`, returns an *optional*: the result, or
`null` when it doesn't fit (chapter 8 covers optionals in depth):

```nox
std := import("std.nox");
using std.prelude;
using std.testing;

// The product of the numbers, or null if it overflows.
product := proc(xs: *[]u32) -> ?u32 {
    total: u32 = 1;
    for x: in xs {
        total = u32.checked.mul(total, x*)? orelse return null;
    }
    return total;
};

test_checked := proc() -> Result(Error) {
    try expect(product([2, 3, 7]&)? == 42);
    try expect(product([65536, 65536]&) == null);
    return .ok;
};
```

So there are four answers to "what if it doesn't fit?", and you pick one
by name: panic (the operators), wrap, saturate, or ask (`checked`).

## Conversions

A conversion that can't lose anything happens by itself: a `u8` into a
`u16`, a `u8` into an `i16`, an `f32` into an `f64`, a `u16` into an
`f32` (which holds every `u16` exactly). Every other conversion is
written:

```nox
std := import("std.nox");
using std.prelude;
using std.testing;

test_conversions := proc() -> Result(Error) {
    big: i64 = 300;
    a := u16.from(big);                   // checked: panics if it doesn't fit
    b := u8.truncate(big);                // keeps the low 8 bits: 300 - 256
    c := i32.from(2.9);                   // floats truncate toward zero
    d := f32.from(big);                   // rounds if needed
    try expect(a == 300 and b == 44 and c == 2 and d == 300.0);
    e := u32.bitcast(f32.from(1.0));      // the same bits, read as another type
    try expect(e == 0x3f800000);
    return .ok;
};
```

- `T.from(x)` converts the *value*, and panics (in checked builds) when it
  doesn't fit in `T`. It's the one to reach for.
- `T.truncate(x)` keeps the low bits of an integer: the value changes,
  on purpose.
- `T.bitcast(x)` keeps the *bits* and changes the type; both types must
  have the same size.

There's no C-style cast that does all three depending on the types,
because a reader then has to work out which of the three a given cast
does.

## Floats

`f32` and `f64` are IEEE floats; `f16`, `f80` (the x87's format) and
`f128` exist everywhere too, computed in software where the processor
or the C compiler has no such float. A float literal is a compile-time float, exact
while the compiler computes with it, rounded once when it becomes a real
type. `f64.inf` and `f64.nan` are what you'd think. A float never
converts to an integer by itself: `i32.from(x)` says how.

```nox
std := import("std.nox");
using std.prelude;
using std.testing;
using std.math;

test_floats := proc() -> Result(Error) {
    third: f32 = 1.0 / 3.0;
    wide: f64 = 1.0 / 3.0;
    try expect(f64.from(third) != wide);           // f32 keeps fewer digits
    try expect(sqrt(2.0) * sqrt(2.0) != 2.0);      // floats are floats
    try expect(fabs(sqrt(2.0) * sqrt(2.0) - 2.0) < 1e-12);
    try expect(floor(pi * 100.0) == 314.0);
    return .ok;
};
```

`std.math` has the usual functions on `f32` and `f64` (`sqrt`, `sin`,
`pow`, `floor`, `round_even`, ...), each giving back the type it was given
(an untyped literal like `2.0` is an `f64`), written in Nox and giving the same bits on every
processor, the constants `pi`, `e` and `tau`, and integer helpers
(`min`, `max`, `clamp`, `abs`, `pop_count`, `clz`, `ctz`, `byte_swap`,
`is_power_of_two`, `div_floor`, `div_ceil`, `div_exact`, `modulo`).

## Operators are methods too

Every number type also has its operators as methods, `a.add(b)`,
`a.neg()`, `a.eq(b)`, and `a.order(b)`, which answers `.less`, `.equal`
or `.greater`. You'll rarely call them directly. They matter in generic
code (chapter 11), where "can I add two `T`s?" is a question the
compiler can answer by looking for `add`:

```nox
std := import("std.nox");
using std.prelude;
using std.testing;

test_methods := proc() -> Result(Error) {
    a: i32 = -7;
    try expect(a.add(10) == 3 and a.order(2) == .less);
    try expect(i32.has.decl("neg") and !u8.has.decl("neg"));   // no negating unsigned
    return .ok;
};
```

## Exercises

1. Write `average(a: u32, b: u32) -> u32` that never overflows, even for
   `average(u32.max, u32.max)`. (Hint: `a / 2 + b / 2`, and the
   remainders.)
2. Rewrite `product` using `u64` for the running total and
   `u32.from` at the end. Which inputs still give `null`, and which now
   panic?
3. Print `u8.truncate(x)` and `u8.from(x)` for `x: i32 = -1`. Explain the
   difference.
