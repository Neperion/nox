# 12. Guards and traits

Chapter 11 ended with a generic procedure that fails, for a type it
can't handle, somewhere inside its body. That's how C++ templates fail,
and it's why their error messages are famous. Rust's answer is traits:
a generic procedure declares what it needs, the type declares what it
offers, and the compiler checks one against the other. Nox's answer is
smaller. A generic block states what it needs with **guards**, ordinary
compile-time `bool` expressions, and types don't declare anything at all.

## `require`

```nox
std := import("std.nox");
using std.prelude;
using std.testing;

with T: type {
    require(T.is.number(), "average works on numbers");

    average := proc(xs: *[]T) -> f64 {
        total := 0.0;
        for x: in xs { total += f64.from(x*) }
        return total / f64.from(xs.len);
    };
}

test_average := proc() -> Result(Error) {
    try expect(average([1, 2, 3, 4]&) == 2.5);
    try expect(average([0.5, 1.5]&) == 1.0);
    return .ok;
};
```

`require(ok, message)` stops compilation when `ok` is false. Inside a
`with T: type` block, the `require` calls are checked for every type the
block is used with, *before* its procedures are compiled, and a failure
is reported at the caller's line:

<!-- fragment -->
```nox
average(["a"&, "b"&]&);
```

```text
error: 'average' can't be used with T = *str: average works on numbers
    average(["a"&, "b"&]&);
note: required at stats.nox:5:5
```

Without a message, the error quotes the requirement and explains it,
down to the reason:

```text
error: 'total' can't be used with T = Money: `numeric(T)` is false
    println(total(xs&).cents);
note: because `Money.is.comparable()` is false
note: because `Money.has.method("order", proc(Money, Money) -> Order)` is false
note: required at money.nox:9:5
```

`require` also works at the top of a procedure that takes `T: type`
(or any compile-time argument), and of a procedure returning a type:

```nox
std := import("std.nox");
using std.prelude;
using std.testing;

Matrix := proc(T: type, R: compl usize, C: compl usize) -> type {
    require(T.is.number());
    require(R > 0 and C > 0, "a Matrix has at least one row and one column");
    return struct { cells: [R][C]T };
};

test_matrix := proc() -> Result(Error) {
    m: Matrix(f32, 2, 3) = .{ .cells = [[1.0, 2.0, 3.0], [4.0, 5.0, 6.0]] };
    try expect(m.cells[1][2] == 6.0);
    return .ok;
};
```

## Predicates: questions types answer

A guard is built from **predicates**, procedures returning a `bool`
known at compile time. Every type answers a standard set, under `T.is`:

| Predicate | True for |
|---|---|
| `T.is.integer()`, `T.is.float()`, `T.is.number()` | integer types, float types, either |
| `T.is.signed()`, `T.is.unsigned()` | |
| `T.is.boolean()`, `T.is.pointer()`, `T.is.many_pointer()`, `T.is.slice()`, `T.is.array()`, `T.is.vector()`, `T.is.optional()` | |
| `T.is.struct()`, `T.is.union()`, `T.is.tuple()`, `T.is.proc()` | |
| `T.is.equatable()` | has `eq: proc(T, T) -> bool` |
| `T.is.comparable()` | has `order: proc(T, T) -> Order` |
| `T.is.arithmetic()` | has `add`, `sub`, `mul`, `div`: `proc(T, T) -> T` |
| `T.is.negatable()` | has `neg: proc(T) -> T` |
| `T.is.bitwise()` | has `bit_and`, `bit_or`, `bit_xor`, `bit_not` |
| `T.is.hashable()` | can be hashed by `x.hash()` (std.hash) |

The last six are **traits**: they check that the type has methods with
the right names *and signatures*. The number types have all of their
methods (chapter 3), slices have `eq` and `order`, and any type of yours
has them when you write them. Nothing to declare: a type with the right
`order` method *is* comparable.

Two more families ask about one member at a time:

- `T.has.field("x")`, `T.has.field("x", f32)`: a struct field or union
  variant, optionally of that type.
- `T.has.decl("len")`: anything attached to the type.
- `T.has.method("area", proc(T) -> f64)`: a declaration of exactly that
  procedure type.

And `T.supports(.op)` asks whether the *operator* works on the type:
`T.supports(.add)` is about `a + b`, `T.supports(.order)` about `a < b`.
The difference with `T.is.arithmetic()` is the difference between `a + b`
(only numbers) and `a.add(b)` (any type with an `add` method).

Predicates are ordinary expressions, so they combine with `and`, `or`
and `!`, and they work outside guards too: `if T.is.integer() { ... }
else { ... }` compiles only the branch that applies.

## Traits of your own

A trait is a procedure taking a type and returning a predicate:

```nox
std := import("std.nox");
using std.prelude;
using std.testing;

// What a shape must have.
shape := proc(T: type) -> bool {
    return T.has.method("area", proc(T) -> f64) and T.has.method("label", proc(T) -> *str);
};

with T: type {
    require(shape(T));

    largest_shape := proc(shapes: *[]T) -> *str {
        best := shapes[0]*;
        for s: in shapes {
            if s*.area() > best.area() { best = s* }
        }
        return best.label();
    };
}

Square := struct { side: f64 };
Square.area := proc(self: Self) -> f64 { return self.side * self.side };
Square.label := proc(self: Self) -> *str { return "square"& };

test_shapes := proc() -> Result(Error) {
    squares := [Square{ 1.0 }, Square{ 3.0 }];
    try expect(largest_shape(squares&).eq("square"&));
    try expect(shape(Square) and !shape(i32));
    return .ok;
};
```

Write a trait as `return a and b and ...`: when it fails, the compiler
lists the calls in that expression that were false, so the trait
explains itself without any extra code.

## Choosing code by what a type can do

Since predicates are compile-time `bool`s, an `if` on one selects code
per type. That's how one generic procedure handles different kinds of
types, where other languages would use overloading or specialization:

```nox
std := import("std.nox");
using std.prelude;
using std.testing;

with T: type {
    require(T.is.comparable() or T.supports(.order), "largest needs an order");

    largest := proc(xs: *[]T) -> T {
        best := xs[0]*;
        for x: in xs {
            if T.supports(.order) {
                if x* > best { best = x* }         // numbers: the operator
            } else {
                if x*.order(best) == .greater { best = x* }   // others: their method
            }
        }
        return best;
    };
}

test_largest := proc() -> Result(Error) {
    try expect(largest([3, 9, 2]&) == 9);
    try expect(largest(["pear"&, "apple"&, "plum"&]&).eq("plum"&));
    return .ok;
};
```

Strings (`*str`) have no `>`, but they have `order` (alphabetical), so
`largest` takes them now, and the guard still rejects a type that has
neither.

## Methods that exist only for some types

A guard on a block that attaches methods to a bare `T` doesn't make
calls fail: it makes the method **not exist** for the types that don't
pass. That's how the standard library gives `neg` to signed integers and
floats but not to `u8`:

```nox
std := import("std.nox");
using std.prelude;
using std.testing;

with T: type {
    require(T.is.integer());
    T.is_even := proc(self: T) -> bool { return self % 2 == 0 };
}

test_conditional := proc() -> Result(Error) {
    n: u32 = 10;
    try expect(n.is_even() and u32.has.decl("is_even"));
    try expect(!f64.has.decl("is_even"));      // floats don't get it
    return .ok;
};
```

Calling `x.is_even()` on an `f64` is then an error that names the
requirement that excluded it.

## Why not Rust's traits?

Rust's traits do more: a type opts in explicitly, the compiler checks a
generic body against the trait alone, and trait objects give dynamic
dispatch. Nox's guards are checks on what the type already has, written
in ordinary code, and evaluated per use. The trade-off, argued at length
in [a blog post on sorting](https://neperion.github.io/noxlang/blog/counterpoint/sorting.html):

- **For:** nothing to learn beyond `bool` expressions; any question about
  a type is a possible requirement (its size, its alignment, a field's
  type, "is it one of these three types"); types from other files work
  without anyone writing `impl` blocks.
- **Against:** a generic body isn't checked against its guards: if it
  uses something the guards didn't require, you find out when a type
  that passes the guards fails in the body. And there's no built-in
  dynamic dispatch: a table of procedure pointers (like `Allocator` or
  `Stream`) is written by hand.

## Exercises

1. Write a trait `container(T)` requiring `len: proc(*T) -> usize`, and a
   generic `is_empty(c: *T) -> bool` guarded by it. Use it with
   `List(i32)` (which has `len`).
2. Write `clamp_all(xs: *mut []T, lo: T, hi: T)` for numbers only. Try it
   with `bool`. Read the error.
3. Add `T.is_odd` to the `is_even` block. Call `f32.from(1.0).is_odd()`
   and read the error.
