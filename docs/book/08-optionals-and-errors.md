# 8. Optionals and errors

Some operations don't always have an answer: the first `x` in a list that
holds none, the value of a key that isn't in a map. Some fail: a file
that doesn't exist, text that isn't a number. Nox handles both with
ordinary values, **optionals** and **results**, and a handful of
operators that make them pleasant: `?`, `=>`, `orelse` and `try`.

There are no exceptions. If a procedure can fail, its return type says
so, and the caller can't use the result without deciding what to do
about the failure.

## Optionals

`?T` is "a `T`, or nothing": its values are those of `T`, plus `null`.

```nox
std := import("std.nox");
using std.prelude;
using std.testing;

index_of := proc(haystack: *[]i32, needle: i32) -> ?usize {
    for x: in haystack, i: in 0.. {
        if x* == needle { return i }        // a usize converts into ?usize
    }
    return null;
};

test_optionals := proc() -> Result(Error) {
    xs := [4, 8, 15, 16];
    found := index_of(xs&, 15);
    try expect(found != null and found? == 2);   // `x?` is the value
    try expect(index_of(xs&, 42) == null);
    return .ok;
};
```

`x?` unwraps: it's the value, and it **panics** if there is none
(`attempt to unwrap null`). Use it when null would be a bug. When null
is a normal outcome, handle it with one of the two tools below.

Unlike Rust's and Swift's `?`, `x?` never returns from the procedure it
is in, even one that returns an optional itself: to give up there, write
`x? orelse return null`. The compiler warns about an `x?` in such a
procedure unless `x` was compared with `null` before; where null can't
happen, say so with `x? orelse std.unreachable()`.

`x?` is the value inside `x`, not a copy of it, so it can be changed
there: `config.port? = 8080`, `player?.health -= 1`, `list? mut&.append(a, 1)`.
A pointer to it, `p := x? mut&`, is good for as long as the value is
there: `x = null;` and then `p*` is a compile error.

An optional pointer `?*T` costs nothing extra: `null` is the null
address. The same goes for any `?T` whose `T` has a bit pattern
to spare: a `?bool` is one byte. The others store a flag next to the
value.

## `=>`: take it if it's there

`=>` assigns to the right: `e => v:` declares `v` and puts the value of
`e` in it, **if `e` has one**, and is itself a `bool` saying whether it
did. That makes it the natural condition of an `if` or a `while`:

```nox
std := import("std.nox");
using std.prelude;
using std.testing;

index_of := proc(haystack: *[]i32, needle: i32) -> ?usize {
    for x: in haystack, i: in 0.. {
        if x* == needle { return i }
    }
    return null;
};

test_arrow := proc() -> Result(Error) {
    xs := [4, 8, 15, 16];
    if index_of(xs&, 8)? => i: {
        try expect(i == 1);                 // here, i is a plain usize
    } else {
        try expect(false);
    }
    hits := 0;
    for n: in [8, 23, 16] {
        if index_of(xs&, n)? => _ { hits += 1 }   // only whether it's there
    }
    try expect(hits == 2);
    return .ok;
};
```

`=>` works with every expression that "may fail to give a value", and
always the same way:

| Expression | Gives no value when |
|---|---|
| `x?` | `x` is null |
| `u.variant` | another variant of the union is active |
| `r.ok`, `r.err` | the result is the other one |
| `a[i]` | `i` is out of bounds |

So `if shape.circle => r: { }` reads a union's payload only if it's
there, and `if args[1] => name: { }` reads an argument only if it was
given. `while it.next()? => item: { }` loops for as long as there are
items.

Add `mut&` to bind a pointer instead of a copy, and change the value in
place: `if config.port? mut& => p: { p* = 8080 }`.

## `orelse`: a fallback

`e orelse fallback` is `e`'s value if it has one, else `fallback`. The
same four kinds of expressions work on the left. The fallback is either a
value of the same type or something that leaves: `return`, `break`,
`continue`, or a panic.

```nox
std := import("std.nox");
using std.prelude;
using std.testing;

Config := struct { port: ?u16 = null, name: ?*str = null };

describe := proc(c: Config) -> u16 {
    port := c.port? orelse 80;                      // a default
    name := c.name? orelse return 0;                // or give up
    return port + u16.from(name.len);
};

test_orelse := proc() -> Result(Error) {
    try expect(describe(.{ .name = "web"& }) == 83);
    try expect(describe(.{ .port = 8000, .name = "api"& }) == 8003);
    try expect(describe(.{ }) == 0);
    xs := [1, 2, 3];
    try expect((xs[5] orelse 0) == 0);              // out of bounds: the fallback
    return .ok;
};
```

`orelse` binds about as tightly as `|`, tighter than comparisons, so
`a? orelse 0 == b` means `(a? orelse 0) == b`.

## Results

A procedure that can fail returns `Result(E, T)`: a union with two
variants, `ok: T` and `err: E`. `std.Result` is defined in Nox, like
this:

<!-- fragment -->
```nox
Result := proc(E: type, T: type = ()) -> type {
    return union { ok: T, err: E };
};
```

`E` is usually a union of the ways the procedure can fail, so the caller
can tell them apart:

```nox
std := import("std.nox");
using std.prelude;
using std.testing;

ParseError := union {
    empty:,
    bad_digit: u8,
    too_large:,
};

parse_u16 := proc(text: *str) -> Result(ParseError, u16) {
    if text.len == 0 { return .empty }              // an err: `empty` is an error variant
    n: u32 = 0;
    for c: in text {
        if c* < '0' or c* > '9' { return .{ .bad_digit = c* } }
        n = n * 10 + (c* - '0');
        if n > u16.max { return .too_large }
    }
    return u16.from(n);                              // an ok
};

test_results := proc() -> Result(Error) {
    try expect(parse_u16("8080"&).ok == 8080);
    r := parse_u16("80a0"&);
    try expect(r == .err and r.err.bad_digit == 'a');
    try expect(parse_u16("99999"&).err == .too_large);
    port := parse_u16(""&).ok orelse 80;             // ignore the error, use a default
    try expect(port == 80);
    return .ok;
};
```

Values convert into the result by themselves: returning a `u16` makes an
`ok`, returning `.empty` or `.{ .bad_digit = c }` makes an `err` holding
that variant. No `Ok(...)`/`Err(...)` wrapping to write.

`r.ok` and `r.err` are the variants' payloads, read like any union
variant: `r.ok` alone panics on an error (it is Rust's `unwrap`),
`r.ok orelse d` gives a default, and `if r.ok => v: { }` takes the value
only if there is one.

## `try`: pass it on

Most code that calls something fallible can't do anything useful about
the failure itself, and gives it to its own caller. `try` does exactly
that: `try e` is `e`'s `ok` value, or returns `e`'s error from the
current procedure.

```nox
std := import("std.nox");
using std.prelude;
using std.testing;

ParseError := union { empty:, bad_digit: u8 };

digit := proc(c: u8) -> Result(ParseError, u8) {
    if c < '0' or c > '9' { return .{ .bad_digit = c } }
    return c - '0';
};

ConfigError := union {
    parse: ParseError,                              // try puts a ParseError here
    out_of_range: u32,
};

read_level := proc(text: *str) -> Result(ConfigError, u8) {
    if text.len == 0 { return .{ .parse = .empty } }
    n: u32 = 0;
    for c: in text {
        n = n * 10 + try digit(c*);                 // a ParseError becomes .parse
    }
    if n > 9 { return .{ .out_of_range = n } }
    return u8.from(n);
};

test_try := proc() -> Result(Error) {
    try expect(read_level("7"&).ok == 7);
    try expect(read_level("x"&).err.parse.bad_digit == 'x');
    try expect(read_level("12"&).err.out_of_range == 12);
    return .ok;
};
```

When the caller's error type differs from the callee's, `try` converts:
into the variant of the caller's union that holds the callee's error type
(here `parse`), or variant by variant when the caller's union has all the
callee's variants, or else into the one variant whose own union takes it
(a `ParseIntError` into a union holding `std.Error`). A conversion that isn't obvious is a compile error,
not a guess.

`try` is a prefix operator binding tighter than `+`: `try f() + 1` is
`(try f()) + 1`.

## `std.Error`: when the details don't matter

Precise error unions are right for libraries, where callers react to the
specific failure. Applications often just want to pass library errors up.
`std.Error` is a union that holds any error of the standard library as it
is, and your own union can hold it as one of its variants:

```nox
std := import("std.nox");
using std.prelude;
using std.testing;

LoadError := union {
    std: Error,                                     // any library error
    too_long: usize,
};

LoadError.describe := proc(self: Self) -> *str {
    switch self {
        .std => e: do { return e.describe() }
        .too_long do { return "input too long"& }
    }
};

load := proc(text: *str) -> Result(LoadError, i64) {
    if text.len > 10 { return .{ .too_long = text.len } }
    return try i64.parse(text);                     // a ParseIntError: into .std, then .parse_int
};

test_error := proc() -> Result(Error) {
    try expect(load("-42"&).ok == -42);
    e := load("12 apples"&).err;
    try expect(e.std.parse_int == .invalid_character);
    try expect(e.describe().eq("not a digit"&));
    try expect(load("1234567890123"&).err.too_long == 13);
    return .ok;
};
```

`std.Error` holds no text and allocates nothing: it is 12 bytes, so a
`Result(Error, u32)` comes back from a call in registers. `describe()`
(on `std.Error` and every error union of the library) says what an error
means in a few words; the payload, such as the index of the bad
character, stays a number for the caller to use or print. There is no
"just a message" error: a failure of your own gets a name in a union of
your own, which callers can `switch` on.

In a procedure returning `Result(Error, T)`, `try` works on every call
into the standard library. Every test in this book returns
`Result(Error)`, short for `Result(Error, ())`, for that reason.

## Error return traces

When `main` returns an error, the program prints it and exits with code
1. In `debug` and `safe` builds it also prints *where the error came
from*: the `return` that created it, then each `try` that passed it up:

```nox
// exit: 1
std := import("std.nox");
using std.prelude;

parse := proc(text: *str) -> Result(Error, u32) {
    if text.len == 0 { return .{ .parse_int = .empty } }
    return 1;
};

load := proc(text: *str) -> Result(Error, u32) {
    return try parse(text);
};

main := proc() -> Result(Error) {
    _ = try load(""&);
    return .ok;
};
```

```text
error: .parse_int(.empty)
error return trace:
    at parse.nox:6:24
    at parse.nox:11:12
    at parse.nox:15:9
```

This is Zig's idea, and it costs almost nothing: no stack unwinding, no
allocation, just a small fixed buffer of locations updated by `try`.

## Panics: for bugs, not for failures

An error is something the program expects and handles: a missing file, a
typo in input. A **panic** is a bug: an index out of bounds, a null
unwrapped, an overflow, a broken invariant. It stops the program at once
with a message and the location, and isn't meant to be caught.

<!-- fragment -->
```nox
std.panic("the cache is corrupted");             // always, in every build
std.assert(len <= capacity);                     // panics if false
std.unreachable();                               // "this can't happen"
```

`std.panic` stops the program in every build. `std.assert` and
`std.unreachable` are checks only in `debug` and `safe` builds: in `fast`
and `small` builds they become promises to the optimizer, as in Zig, so
`std.assert(i < s.len)` can make a later bounds check vanish. Reaching a
broken promise there is undefined behavior, which is why they are for
bugs, not for input.

The line between them is a design decision you make in every API: return
an error for what *callers* might reasonably cause and handle; panic for
what only a bug in *your* code could cause.

## Exercises

1. Write `first_word(text: *str) -> ?*str`, returning the text up to its
   first space, or null for an empty text. Use it in a `while` with `=>`
   to split a sentence into words.
2. Give `ParseError` a variant `negative:` and make `parse_u16` accept a
   leading `-` only to return it. Which `switch` statements need
   updating?
3. Give `ConfigError` a `describe` method, and print it from a `main`
   that calls `read_level`. Where would "level 12 is too high" (with the
   number) have to be written?
