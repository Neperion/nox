# 6. Arrays, pointers and slices

This chapter is the heart of "low level": where values live, and how code
reaches them. Nox has one guiding rule here, and once you have it, the
syntax follows: **a value is a value, an address is an address, and Nox
never turns one into the other without you writing it.**

## Arrays are values

`[N]T` is `N` values of type `T`, side by side. An array is a value like
an integer: assigning it copies all of it, passing it to a procedure
passes a copy, and two arrays compare element by element.

```nox
std := import("std.nox");
using std.prelude;
using std.testing;

test_arrays := proc() -> Result(Error) {
    a := [1, 2, 3];                     // [3]i32
    b := a;                             // a copy
    b[0] = 100;
    try expect(a[0] == 1 and b[0] == 100);
    try expect(a == [1, 2, 3] and a.len == 3);

    zeros: [8]u8 = [0].repeat(8);       // built at compile time
    both := [1, 2].cat([3, 4]);         // [4]i32
    try expect(zeros[7] == 0 and both[3] == 4);

    fill: [4]u32;                       // undefined: a loop fills it
    for i: in 0..4 { fill[i] = u32.from(i) * 10 }
    try expect(fill[3] == 30);

    grid := [[1, 2], [3, 4]];           // an array of arrays
    try expect(grid[1][0] == 3);
    return .ok;
};
```

`[.]T` takes the length from the value: `msg: [.]u8 = "hello";` is a
`[5]u8`. Indexing is checked: `a[3]` on a `[3]i32` panics in checked
builds (`index out of bounds`), and doesn't compile at all when the index
is known at compile time.

## Pointers

`x&` is the address of `x`, a **pointer**. `p*` is what `p` points to.
`*T` is a read-only pointer to a `T`; to write through a pointer, you need
a `*mut T`, which `x mut&` gives.

```nox
std := import("std.nox");
using std.prelude;
using std.testing;

double_it := proc(x: *mut i32) {
    x* *= 2;
};

test_pointers := proc() -> Result(Error) {
    n: i32 = 21;
    double_it(n mut&);                  // the call shows that n may change
    try expect(n == 42);
    r := n&;                            // a *i32: read-only
    try expect(r* == 42 and r.type == *i32);
    return .ok;
};
```

Mutability belongs to the pointer, not to the variable: locals are
always writable, and a `*mut T` converts to a `*T` but never back. A
procedure taking a `*T` promises not to change what you pass.

A `*T` is never null. A pointer that may be absent is an *optional*
pointer, `?*T` (chapter 8), which costs nothing more: `null` is stored as
the null address.

Nothing dereferences for you: a field through a pointer is `p*.field`, a
method taking `Self` through a pointer is `p*.method()`. In exchange, a
reader always knows when memory is being reached through an address.

## Slices

An array's length is part of its type, which makes arrays awkward to
pass around: a procedure taking `[3]i32` doesn't take a `[4]i32`. A
**slice**, `*[]T`, is a pointer plus a length: it views any number of
`T`s stored one after another. `s.ptr` and `s.len` are its two parts.

```nox
std := import("std.nox");
using std.prelude;
using std.testing;

sum := proc(xs: *[]i32) -> i32 {
    total := 0;
    for x: in xs { total += x* }
    return total;
};

test_slices := proc() -> Result(Error) {
    small := [1, 2, 3];
    big := [10, 20, 30, 40, 50];
    try expect(sum(small&) == 6 and sum(big&) == 150);   // *[N]T converts to *[]T
    try expect(sum(big&[1..3]) == 50);                    // a part: items 1 and 2
    try expect(sum(big&[3..]) == 90 and sum(big&[..2]) == 30);
    return .ok;
};
```

The slicing syntax is `x[a..b]` (from `a` to `b` excluded), `x[a..]`,
`x[..b]`, `x[..=b]` and `x[..]`. On an array *value* it gives that part of
the array, as a value (a copy); its address, `big&[1..3]` (or the same
thing written `big[1..3]&`), is the slice. On a slice or a pointer to an
array it gives a slice directly. For a writable slice, `big mut&[1..3]`.

### Indexing a slice gives a pointer

Here is the one rule in Nox that surprises people coming from C:

```nox
std := import("std.nox");
using std.prelude;
using std.testing;

test_indexing := proc() -> Result(Error) {
    data := [5, 6, 7];
    arr_item := data[1];                // an array: the element
    s := data mut&[..];
    p := s[1];                          // a slice: a *mut i32, the element's address
    p* = 60;
    try expect(arr_item == 6 and data[1] == 60 and p.type == *mut i32);
    s[2]* += 1;                         // read and write through it
    try expect(data[2] == 8);
    return .ok;
};
```

Why? A slice is a pointer, and in Nox what you reach through a pointer
is reached by address: `p*` is how you read it. Indexing an array gives
the element because the array *is* the elements; indexing a slice gives
the element's address because the slice only *points at* them. `for`
follows the same rule: over an array it gives elements (copies), over a
slice it gives pointers, so that's how you change elements in a loop:

```nox
std := import("std.nox");
using std.prelude;
using std.testing;

scale := proc(xs: *mut []f64, k: f64) {
    for x: in xs { x* *= k }
};

test_by_reference := proc() -> Result(Error) {
    v := [1.0, 2.0, 4.0];
    scale(v mut&, 0.5);
    try expect(v == [0.5, 1.0, 2.0]);
    for x: in v mut& { x* += 1.0 }       // the same thing in place
    try expect(v[2] == 3.0);
    return .ok;
};
```

Copying into a slice or an array is an assignment to a range:
`dst[0..n] = src;`. Bounds are checked, including that both sides have the
same length. `dst* = src*;` copies all the items of a slice, as
`dst[..] = src;` does, while `dst = src;` copies none: it makes `dst` point
to the items of `src`.

## Many-item pointers

`[*]T` is a pointer to some number of `T`s, number unknown: C's `T *`. It
is the only pointer with arithmetic (`p + 1`, `p - q`) and ordering
(`p < q`), and indexing it isn't bounds-checked, because there are no
bounds to check. You'll meet it when talking to C (chapter 17) and in
low-level code such as allocators; everywhere else a slice is better.
`a[&]` is the many-item pointer to an array's first element, and `s.ptr`
the one inside a slice.

```nox
std := import("std.nox");
using std.prelude;
using std.testing;

test_many := proc() -> Result(Error) {
    data := [10, 20, 30, 40];
    p := data[&];
    p += 2;
    try expect(p[0]* == 30 and p - data[&] == 2);
    s := p[0..2];                       // give it a length: a slice again
    try expect(s.len == 2 and s[1]* == 40);
    return .ok;
};
```

## Strings

A string literal, `"hello"`, has type `str`: text, bytes that are valid
UTF-8, with a length known at compile time. Like `int`, a `str` exists
only at compile time; a program reaches its string through a pointer,
written out: `"hello"&` is a `*str`. A `*str` is also a `*[]u8`, a
read-only slice of its bytes, so everything above applies to it:
indexing and slicing give bytes, and a `*str` goes wherever bytes are
read. The other way needs a check, since not every run of bytes is text
(chapter 10).

```nox
std := import("std.nox");
using std.prelude;
using std.testing;

count_byte := proc(bytes: *[]u8, b: u8) -> usize {
    n: usize = 0;
    for c: in bytes {
        if c* == b { n += 1 }
    }
    return n;
};

test_strings := proc() -> Result(Error) {
    greeting := "hello, world"&;
    try expect(greeting.len == 12 and count_byte(greeting, 'o') == 2);
    try expect(greeting[0]* == 'h' and greeting[7..].eq("world"&));
    try expect("é"&.len == 2);                  // bytes, not characters
    shout: [5]u8 = "hello";                     // its bytes, in an array to change
    shout[0] = 'H';
    try expect(shout&[..].eq("Hello"&));
    return .ok;
};
```

A literal takes the type its place asks for, as an integer literal does:
`"hello"` fills a `[5]u8` above, and is a `str` when nothing asks.
`a.eq(b)` compares contents; `==` on two slices isn't allowed, because it
would be ambiguous (the same address, or the same bytes?). Chapter 10
covers text properly: `String`, characters, formatting.

## Pointers that stop being valid

A pointer is only as good as the memory it points to. The compiler
refuses the cases it can see for sure: returning the address of a local
variable or parameter, and storing one in a global:

<!-- fragment -->
```nox
first := proc() -> *i32 {
    x: i32 = 1;
    return x&;
};
```

```text
error: returns the address of local variable 'x', which is gone once 'first' returns
```

Beyond what it can prove, it says nothing: Nox doesn't have Rust's
borrow checker. Chapter 9 shows what that means in practice, and which
habits keep pointers valid.

## Exercises

1. Write `reverse(xs: *mut []i32)` that reverses in place, swapping
   `xs[i]*` and `xs[xs.len - 1 - i]*`.
2. Write `max_index(xs: *[]f64) -> usize`. What should it do with an empty
   slice? (Chapter 8 has a better answer than a panic.)
3. Pass `"hello"&` to `reverse` after making it a `[.]u8` array. Why can't
   you pass `"hello"&` itself?
