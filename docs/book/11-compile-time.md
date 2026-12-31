# 11. Compile time

Part III is about the part of Nox that runs *before* your program does.
The compiler doesn't just translate Nox: it can run it. Ordinary Nox
procedures compute constants, build types, check invariants and choose
code, while compiling. That one ability does most of what other languages
spread over templates, macros, generics syntax, `constexpr` and code
generators.

## Constants computed by procedures

A top-level constant must be known at compile time, and any ordinary
procedure can be called to compute it:

```nox
std := import("std.nox");
using std.prelude;
using std.testing;

is_prime := proc(n: u32) -> bool {
    if n < 2 { return false }
    d: u32 = 2;
    while d * d <= n {
        if n % d == 0 { return false }
        d += 1;
    }
    return true;
};

// The first `N` primes, as an array: computed by the compiler.
primes := proc(N: compl usize) -> [N]u32 {
    out: [N]u32;
    n: u32 = 2;
    for i: in 0..N {
        while !is_prime(n) { n += 1 }
        out[i] = n;
        n += 1;
    }
    return out;
};

PRIMES := primes(10);
TABLE_SIZE := PRIMES[9];

test_constants := proc() -> Result(Error) {
    try expect(PRIMES[0] == 2 and TABLE_SIZE == 29);
    buckets: [TABLE_SIZE]u8;                 // a constant sizes an array
    try expect(buckets.len == 29);
    try expect(is_prime(97));                // the same procedure, at run time
    return .ok;
};
```

`is_prime` is called twice: by the compiler (through `primes`) and by
the program. Nothing marks it as one or the other; a procedure runs at
compile time whenever its result is *needed* there. In the compiled
program, `PRIMES` is just ten numbers.

The interpreter that runs code at compile time handles most of the
language: variables, loops, `if`, `switch`, structs, arrays, optionals,
results and `try`. A panic during compile-time evaluation is a compile
error at that line, so `std.assert` at the top level is a static
assertion.

It is quick enough for tables of thousands of items, not for long
computations: the error `compile-time code runs too long` stops a constant
after ten million steps, about a second, so that an endless loop doesn't
hang the build. Each constant is worked out once, however many others read
it.

## `compl`: arguments known at compile time

`N: compl usize` in `primes` marks a **compile-time parameter**: its
argument must be known while compiling, and each distinct value gets its
own copy of the procedure. Inside, `N` is a constant, so it can size an
array (`[N]u32`). Parameters of type `type` are always compile-time, and
so are those whose type only exists at compile time (`str`, `proc(...)`).

A `compl` parameter is also how code becomes *specialized*: since the
value is known in each copy, an `if` or `switch` on it compiles only the
branch taken.

```nox
std := import("std.nox");
using std.prelude;
using std.testing;

Order := union { ascending:, descending: };

// One copy per order: each has only its own comparison.
is_sorted := proc(xs: *[]i32, order: compl Order) -> bool {
    for i: in 1..xs.len {
        switch order {
            .ascending do { if xs[i - 1]* > xs[i]* { return false } }
            .descending do { if xs[i - 1]* < xs[i]* { return false } }
        }
    }
    return true;
};

test_compl := proc() -> Result(Error) {
    try expect(is_sorted([1, 2, 2, 5]&, .ascending));
    try expect(is_sorted([9, 4, 1]&, .descending) and !is_sorted([1, 3]&, .descending));
    return .ok;
};
```

A procedure whose *result* is marked `compl` (`-> compl bool`) always
runs at compile time, wherever it's called: the predicates of the next
chapter are written that way. The result can be any plain value: a number,
a text (`-> compl str`), a union, a struct, an array. A table made that way
is part of the program's data, so indexing it costs what a constant's does.

## Types are values

`i32`, `*str`, `[4]u8` and `struct { ... }` are values of type `type`,
known at compile time. They can be stored in constants, passed to
procedures, compared, and returned. A procedure returning a `type` is how
Nox does generic types:

```nox
std := import("std.nox");
using std.prelude;
using std.testing;

// A pair of two values of the same type.
Pair := proc(T: type) -> type {
    return struct { first: T, second: T };
};

// A ring buffer of N items of type T.
Ring := proc(T: type, N: compl usize) -> type {
    return struct {
        items: [N]T = undefined,
        start: usize = 0,
        len: usize = 0,
    };
};

test_types := proc() -> Result(Error) {
    p: Pair(f32) = .{ 1.5, 2.5 };
    try expect(p.second == 2.5);
    try expect(Pair(f32) == Pair(f32) and Pair(f32) != Pair(f64));
    Small := Ring(u8, 4);                      // a local constant holding a type
    r: Small = .{ };
    try expect(r.items.len == 4 and Small.size >= 4 + 2 * usize.size);
    return .ok;
};
```

Calls of a procedure returning a type are **memoized**: `Pair(f32)` is
the same type each time it's written, so values of it are interchangeable.

Inside a procedure, a local whose value is a type (like `Small`) is a
constant, as is one declared with the compile-time integer type `int`.

## Generic procedures: `with`

`with T: type { ... }` declares procedures that work for any type `T`.
The compiler infers `T` from the arguments at each call, and compiles one
copy per type used:

```nox
std := import("std.nox");
using std.prelude;
using std.testing;

with T: type {
    largest := proc(xs: *[]T) -> T {
        best := xs[0]*;
        for x: in xs {
            if x* > best { best = x* }
        }
        return best;
    };

    swap := proc(a: *mut T, b: *mut T) {
        (a*, b*) = (b*, a*);
    };
}

test_generic := proc() -> Result(Error) {
    try expect(largest([3, 9, 2]&) == 9);
    try expect(largest([1.5, -2.0]&) == 1.5);
    x := 1;
    y := 2;
    swap(x mut&, y mut&);
    try expect(x == 2 and y == 1);
    return .ok;
};
```

`largest` works for any `T` with `>`: here `i32` and `f64`. What happens
with a type that *doesn't* have `>`, such as `*str`? The body fails to
compile, with a note pointing at your call:

```text
error: invalid operands to '>': '*str' and '*str'
    if x* > best { best = x* }
note: in largest(T = *str), used at sort.nox:20:23
```

That works, but the error talks about the inside of `largest`. The next
chapter shows how to make it talk about your call instead (and how to
write a `largest` that also takes strings, which have an `order`
method).

`T` comes only from the arguments' types. A procedure that works on a
type without taking a value of it, such as counting a union's variants,
takes the type as a parameter instead, like `Pair` above:
`count := proc(T: type) -> usize { return T.variants.len }`, called as
`count(Shape)`. Written inside `with T: type`, with no parameter naming
`T`, it's an error where it's declared, since no call could decide `T`.

### Methods for every type a procedure makes

`with` also attaches methods to every type built by a type-returning
procedure. The pattern `Ring(T, N).method` matches the receiver's type,
recovering `T` and `N`:

```nox
std := import("std.nox");
using std.prelude;
using std.testing;

Ring := proc(T: type, N: compl usize) -> type {
    return struct {
        items: [N]T = undefined,
        start: usize = 0,
        len: usize = 0,
    };
};

with T: type, N: usize {
    // Adds `x`, dropping the oldest item when full.
    Ring(T, N).push := proc(this: *mut Self, x: T) {
        end := (this*.start + this*.len) % N;
        this*.items[end] = x;
        if this*.len == N {
            this*.start = (this*.start + 1) % N;
        } else {
            this*.len += 1;
        }
    };

    Ring(T, N).get := proc(self: Self, i: usize) -> ?T {
        if i >= self.len { return null }
        return self.items[(self.start + i) % N];
    };
}

test_ring := proc() -> Result(Error) {
    r: Ring(u32, 3) = .{ };
    for i: u32 in 1..=5 { r mut&.push(i) }       // 4 and 5 push out 1 and 2
    try expect(r.get(0)? == 3 and r.get(2)? == 5 and r.get(3) == null);
    return .ok;
};
```

This is exactly how the standard library's `List(T)` and `HashMap(K, V)`
are written: a procedure returning a struct, and a `with` block of
methods.

### Types that refer to themselves

A type-returning procedure can declare its result before defining it, so
that nested types can mention it:

```nox
std := import("std.nox");
using std.prelude;
using std.testing;

Tree := proc(T: type) -> type {
    R: type;
    R.Node := struct { value: T, left: ?*R.Node = null, right: ?*R.Node = null };
    R = struct { root: ?*R.Node = null };
    return R;
};

test_tree := proc() -> Result(Error) {
    leaf := Tree(i32).Node{ .value = 2 };
    root := Tree(i32).Node{ .value = 1, .left = leaf& };
    t: Tree(i32) = .{ .root = root& };
    try expect(t.root?*.left?*.value == 2);
    return .ok;
};
```

## Code that runs at the top level

A statement outside any procedure runs at compile time, in every program
that loads the file. It's where a file checks its own assumptions:

```nox
std := import("std.nox");
builtin := import("builtin");

Header := struct.ordered { magic: u32, version: u16, flags: u16 };
std.assert(Header.size == 8);                          // a layout assumption
std.assert(builtin.target.pointer_bits >= 32);         // a platform assumption

main := proc() {
    std.println(Header.size);
};
```

```output
8
```

Two more compile-time tools:

- `builtin.read_file("data.txt")` reads a file *while compiling*, giving
  its contents as a `str`: data embedded in the executable.
- `builtin.compile_time()` is true while the compiler is running the
  code, for the rare procedure that must behave differently there.

## Exercises

1. Write `fib_table(N: compl usize) -> [N]u64` and make a constant
   `FIBS := fib_table(50);`. Then try `fib_table(100)`. What does the
   compiler say, and why at compile time?
2. Give `Ring` a method `is_full(self) -> bool` and a method
   `oldest(self) -> ?T`.
3. Write `with T: type { count_equal := proc(xs: *[]T, x: T) -> usize }`
   and call it with a struct type. Does it compile? (Structs compare
   field by field.) With a struct holding a `*str`?
