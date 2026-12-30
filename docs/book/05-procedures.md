# 5. Procedures

Nox calls its functions *procedures*, and writes them as values:
`name := proc(parameters) -> ReturnType { body };`. That small choice has
consequences you'll meet throughout the book: a procedure can be stored
in a constant, passed to another procedure, returned by one, and
inspected like any other value.

## Parameters and results

```nox
std := import("std.nox");
using std.prelude;
using std.testing;

// The greatest common divisor, by Euclid's algorithm.
gcd := proc(a: u64, b: u64) -> u64 {
    x := a;
    y := b;
    while y != 0 {
        (x, y) = (y, x % y);
    }
    return x;
};

// Parameters may have defaults; the ones at the end can then be left out.
clamp := proc(x: i32, lo: i32 = 0, hi: i32 = 100) -> i32 {
    return lo if x < lo else hi if x > hi else x;
};

test_procedures := proc() -> Result(Error) {
    try expect(gcd(48, 18) == 6);
    try expect(clamp(150) == 100 and clamp(-5) == 0 and clamp(150, 0, 255) == 150);
    return .ok;
};
```

Parameters are **copies**, and they are ordinary variables: a procedure
can change its own copy without anyone seeing. To let a procedure change
the caller's variable, pass a pointer (chapter 6). There are no reference
parameters that look like values at the call: if a call can change your
variable, the call says so with `mut&`.

A procedure without `->` returns nothing (more precisely `()`, the unit
type) and may end without `return`. A procedure *with* a result type must
end every path with `return value;`: nothing is returned implicitly, and
falling off the end is a compile error, not a garbage value. A path also
counts as ended by a call that never returns (`std.panic`), and by a
`while true` loop with no `break`.

## Methods

A procedure attached to a type with `Type.method := ...` is a method. Inside
it, `Self` is that type.

```nox
std := import("std.nox");
using std.prelude;
using std.testing;

Counter := struct { count: u32 = 0, step: u32 = 1 };

// A method that reads: it takes a copy, named `self` by convention.
Counter.next := proc(self: Self) -> u32 {
    return self.count + self.step;
};

// A method that changes: it takes a pointer, named `this` by convention.
Counter.advance := proc(this: *mut Self) {
    this*.count += this*.step;
};

// A method with no receiver: a constructor.
Counter.by := proc(step: u32) -> Self {
    return .{ .step = step };
};

test_methods := proc() -> Result(Error) {
    c := Counter.by(5);
    c mut&.advance();
    c mut&.advance();
    try expect(c.count == 10 and c.next() == 15);
    try expect(Counter.next(c) == 15);       // the same call, spelled out
    return .ok;
};
```

`x.method(args)` passes `x` as the first argument, *exactly as written*.
Nox never takes an address or dereferences for you, so a method that
takes `*mut Self` is called on `c mut&`, and one taking `*Self` on `c&`.
It's more to type than in C++ or Rust, and it's on purpose: reading
`c mut&.advance()`, you know `c` may change; reading `c.next()`, you know
it can't.

The `self`/`this` names are a convention, not a rule: `self` for a copy
(`self.count`), `this` for a pointer (`this*.count`), so the body shows
which one it has.

Methods can be attached to *any* type, including the builtin ones: a file
can add `i32.clamp := proc(...)`. Chapter 14 explains how that stays
local to the file that does it.

## Recursion

Procedures can call themselves, and each other, in any order: top-level
declarations can refer to names declared later.

```nox
std := import("std.nox");
using std.prelude;
using std.testing;

is_even := proc(n: u32) -> bool { return true if n == 0 else is_odd(n - 1) };
is_odd := proc(n: u32) -> bool { return false if n == 0 else is_even(n - 1) };

test_recursion := proc() -> Result(Error) {
    try expect(is_even(10) and is_odd(7));
    return .ok;
};
```

## Procedures as values

A procedure is a value, of a procedure *type* such as
`proc(i32, i32) -> i32`. Like types, these values exist only while
compiling: passing one to a parameter of type `proc(...)` makes a copy of
the receiving procedure specialised for it, so the call is direct (and
can be inlined), as with a C++ template.

```nox
std := import("std.nox");
using std.prelude;
using std.testing;

apply_twice := proc(f: proc(i32) -> i32, x: i32) -> i32 {
    return f(f(x));
};

inc := proc(x: i32) -> i32 { return x + 1 };

test_values := proc() -> Result(Error) {
    try expect(apply_twice(inc, 5) == 7);
    // a procedure literal; its types come from where it is passed
    try expect(apply_twice(proc(x:) -> { return x * 3 }, 2) == 18);
    return .ok;
};
```

When the choice of procedure is only known at run time, use a
**procedure pointer**: `f&` gives a `*proc(...)`, which can be stored in
variables, arrays and structs like any pointer, and is called with
`p*(args)`:

```nox
std := import("std.nox");
using std.prelude;
using std.testing;

add := proc(a: i32, b: i32) -> i32 { return a + b };
mul := proc(a: i32, b: i32) -> i32 { return a * b };

Op := *proc(i32, i32) -> i32;

test_pointers := proc() -> Result(Error) {
    ops: [2]Op = [add&, mul&];
    results: [2]i32;
    for op: in ops, r: in results mut& {
        r* = op*(3, 4);                       // a call through the pointer
    }
    try expect(results[0] == 7 and results[1] == 12);
    return .ok;
};
```

The `*` in `op*(3, 4)` is not decoration: a call through a pointer is an
indirect call, the compiler can't inline it, and Nox shows that in the
code.

## Closures that don't escape

A procedure written inside another can use the outer one's local
variables, as long as it doesn't outlive the call that runs it. Here the
literal adds to `total`, which belongs to `test_closure`:

```nox
std := import("std.nox");
using std.prelude;
using std.testing;

each := proc(n: i32, f: proc(i: i32)) {
    for i: in 0..n {
        f(i);
    }
};

test_closure := proc() -> Result(Error) {
    total: i32 = 0;
    each(4, proc(i:) -> { total += i });
    try expect(total == 6);
    return .ok;
};
```

The closure reaches `total` by reference: its address goes, with those
of any other locals it uses, into a small struct on the caller's stack,
and the closure receives that struct as a hidden argument. Nothing is
allocated, and since a procedure parameter is a compile-time parameter,
`each` is compiled for this closure and usually inlines it.

One rule keeps this honest: a closure that changes a local can't be
given in a call that also passes that same local by pointer, as in
`each_item(data&[..], proc(x:) -> { data[0] = x })`. The callee could be
walking `data` while the closure changes it (or, for a list, moves its
memory), which is exactly the bug Rust's borrow checker and Swift's
exclusivity rule are there to catch; Nox refuses it at compile time.
Reading the same local in both places is fine.

What the closure can't do is outlive `test_closure`: it has no address
(`f&` is an error), so it can't be stored in a variable, returned, or
handed to a thread. That rules out the classic example of other
languages:

<!-- fragment -->
```nox
make_adder := proc(n: i32) -> proc(i32) -> i32 {
    return proc(x: i32) -> i32 { return x + n };
};
```

A closure that outlives `make_adder` has to keep `n` somewhere, which
means memory that someone allocates and someone frees, behind the code's
back. Nox doesn't do things behind the code's back, so a context that
must last is passed explicitly instead: as a struct with a method, or as
a procedure and a tuple of its arguments. `builtin.call(f, args)` calls
`f` with the items of the tuple `args`, which is how the standard library
starts threads and tasks with arguments (chapter 16):

```nox
std := import("std.nox");
builtin := import("builtin");
using std.prelude;
using std.testing;

Adder := struct { n: i32 };
Adder.apply := proc(self: Self, x: i32) -> i32 { return x + self.n };

scale := proc(x: i32, factor: i32) -> i32 { return x * factor };

test_context := proc() -> Result(Error) {
    add5 := Adder{ 5 };
    try expect(add5.apply(10) == 15);
    try expect(builtin.call(scale, (6, 7)) == 42);
    return .ok;
};
```

## The caller's location

A default value has to be known while compiling, since a call that leaves
it out doesn't show it: `id: u32 = next_id()` is an error, not a call that
runs behind your back. One thing is known for each call, and that makes
`builtin.caller_location()` useful as a default: it gives
`"file:line:col"` of the place that called the procedure. That's how `std.assert` and
`std.panic` report where *your* code failed rather than where they are:

```nox
std := import("std.nox");
builtin := import("builtin");
using std.prelude;
using std.testing;

check := proc(ok: bool, location: *str = builtin.caller_location()&) -> ?*str {
    return null if ok else location;
};

test_location := proc() -> Result(Error) {
    failed := check(1 > 2)?;
    try expect(failed.ends_with(":11:20"&));     // this line, at the call's `(`
    return .ok;
};
```

## Never returning

A procedure that never returns (it exits, panics or loops forever) has
the return type `builtin.Never`, a union with no variants, so no value.
A call to it fits wherever a value of any type is expected, which is what
makes `x? orelse std.panic("...")` type-check. `std.panic`, `std.exit`
and `std.unreachable` are such procedures.

## Modifiers

`proc.inline(...)` asks for a procedure to be inlined at every call, and
`proc.noinline(...)` for it never to be (a rarely taken path kept out of
the hot code, or a procedure you want to see on its own in a profile);
`proc.callconv(.C)` sets the calling convention (chapter 17). They
combine: `proc.inline.callconv(.C)(...)`.

## Exercises

1. Write `Counter.reset := proc(this: *mut Self)` and call it. Then try
   calling it as `c.reset()` and read the error.
2. Write `sum_with(f: proc(i32) -> i32, xs: *[]i32) -> i32` that sums
   `f(x)` over `xs`, and call it with a procedure literal that squares.
3. Write a `Calculator` struct holding an array of four `Op` pointers and
   a method `run(self, index, a, b)`. What happens with an index out of
   range?
