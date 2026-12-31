# Nox by example

A tour of Nox through small, complete programs. Every `nox` block on this
page is compiled and run by the test suite (`bin/nox run tests/run.nox -- tour`).
A block with `test` procedures must pass them, and an `output` block right
after a program must match what it prints. The [language reference](../reference/language.md)
gives the precise rules, and [the book](../book/README.md) covers the same ground slowly,
chapter by chapter, with the reasons behind each feature. To try things
out as you read, use the ▶ button at the top right of a block (on the
website): it runs the program in the playground, in your browser, where
you can change it and run it again. For exercises, take the
[guided tour](https://neperion.github.io/noxlang/tour/index.html): short
lessons, each with a program to finish on the page.

## Hello world

```nox
std := import("std.nox");

main := proc() {
    std.println("Hello, world!");
};
```

```output
Hello, world!
```

Top-level declarations can appear in any order. `name := value` declares a
constant, and procedures are values like any other. `println` prints one
value; to print several, use an f-string: `std.println(f"{a} and {b}")`.
Like the rest of the standard library, it is written in Nox (`lib/std.nox`).

## Comments

```nox
println := import("std.nox").println;

main := proc() {
    // Comments start with `//` and run to the end of the line.
    // There are no block comments: every line can be read on its own.
    println("Hello!"); // a trailing comment
};
```

```output
Hello!
```

## Values

```nox
std := import("std.nox");
print := std.print;

main := proc() {
    // integers
    one_plus_one: i32 = 1 + 1;
    print(f"1 + 1 = {one_plus_one}\n");

    // floats
    seven_div_three: f32 = 7.0 / 3.0;
    print(f"7.0 / 3.0 = {seven_div_three}\n");

    // booleans
    print(f"{true and false} {true or false} {!true}\n");

    // optionals
    maybe: ?*str = null;
    print(f"{maybe.type}: {maybe}\n");
    maybe = "hi"&;
    print(f"{maybe.type}: {maybe}\n");

    // results: a union of a value and an error
    number_or_error: std.Result(std.Error, i32) = .{ .os = .not_found };
    print(f"{number_or_error}\n");
    number_or_error = 1234;
    print(f"{number_or_error}\n");
};
```

```output
1 + 1 = 2
7.0 / 3.0 = 2.3333333
false true false
?*str: null
?*str: hi
.err(.os(.not_found))
.ok(1234)
```

## Strings and characters

A string literal is a `str`: text, bytes that are valid UTF-8, whose
length is only known at compile time, so like `int` or `type` a `str`
value exists only at compile time. At run time a string is reached
through a pointer, written out: `"hello"&` is a `*str`. A `*str` is also
a `*[]u8`, its bytes; the other way takes a check, `(*str).parse(bytes)`
(an error when they aren't UTF-8) or `(*str).from(bytes)` (a panic). Like
an integer literal, a string literal takes the type its place asks for:
`str`, `[]u8`, a byte array (`[5]u8`, `[.]u8`) or a C string. Character
literals are Unicode code points: a `char` (`c := 'é'`), or a number where
one is wanted (`text[1]* == 'e'`). `text.chars()` walks a text's `char`s.

From here on, examples start with `using std.prelude;`, which brings the
names nearly every program uses (`print`, `println`, `panic`, `assert`,
`Error`, `Result`, `Allocator`, ...), and tests add `using std.testing;`
for `expect` and the testing allocator.

```nox
std := import("std.nox");
using std.prelude;
using std.testing;

test_strings := proc() -> Result(Error) {
    word := "hello";                // a str, known at compile time
    try expect(word.len == 5 and word.type == str);
    bytes: [.]u8 = "hello";         // [5]u8: indexing an array gives the byte
    try expect(bytes[1] == 'e' and bytes == ['h', 'e', 'l', 'l', 'o']);
    text: *str = "hello"&;          // text: indexing gives a pointer to a byte
    try expect(text[1]* == 'e' and text.len == 5);
    try expect('e' == '\x65');
    try expect(u32.from('💯') == 128175);
    try expect("💯"&.eq("\xf0\x9f\x92\xaf"&));
    raw := `C:\no\escapes here, `` is a backtick`;
    try expect(raw[2] == '\\');
    s := "world";
    try expect(f"hello {s}"&.eq("hello world"&));  // known now: a str, like a literal
    n := text.len;                  // known only at run time
    buf: [32]u8;
    line := try f"{text} has {n} bytes".write_to(buf mut&);
    try expect(line.eq("hello has 5 bytes"&));
    return .ok;
};
```

Escapes: `\n \r \t \\ \' \" \{ \} \0 \xNN \u{NNNN}`. Raw strings use
backticks.

An f-string whose values are all known at compile time is a string. One
with values known only at run time is a `Format`: nothing is built until
it is passed to what writes it out (`println(f"...")`, `w.print(f"...")`,
or its `write_to(buf)` and `allocate(a)` methods to get the text), which formats it
straight into its own output. A `Format` points to the values it prints,
so it can be passed but not kept: `line := f"{n}";` is an error.

## Variables

```nox
std := import("std.nox");
using std.prelude;
using std.testing;

LIMIT := 10;                // top-level declarations are constants
static counter: u32 = 0;    // `static` makes a mutable global

take_u8 := proc(x: u8) -> u8 { return x };

test_variables := proc() -> Result(Error) {
    a: i32 = 5;             // explicit type
    a += 1;                 // locals are mutable
    b := 3;                 // inferred from its uses...
    _ = take_u8(b);         // ...here: u8
    try expect(b.type == u8);
    c := 7;                 // nothing decides: i32
    try expect(c.type == i32);
    d := 0.5;               // floats default to f64
    try expect(d.type == f64);
    e:;                     // type taken from the first assignment
    e = a;
    try expect(e.type == i32 and e == 6);
    counter += 1;
    try expect(counter == 1 and LIMIT == 10);
    N: int = 4;             // `int` is compile-time only: N is a constant
    buffer: [N * 2]u8;      // undefined until written
    try expect(buffer.len == 8);
    f: i32;
    if a > 5 { f = 1 } else { f = 2 }
    try expect(f == 1);     // fine: assigned on every path
    return .ok;
};

test_destructuring := proc() -> Result(Error) {
    (x:, y:) = (1, 2);
    try expect(x == 1 and y == 2);
    (y, x) = (x, y);
    try expect(x == 2 and y == 1);
    return .ok;
};

@"identifier with spaces" := 0xff;

test_quoted_identifiers := proc() -> Result(Error) {
    try expect(@"identifier with spaces" == 255);
    return .ok;
};
```

A local declared without a value (`x: T;`) is undefined, and reading it
before it has been assigned on every path is a compile error. **Be
aware** that writing one field or element (`p.x = 1`, `buf[i] = 0`), or
passing `buf mut&` or `buf mut&[..]` along, counts as initializing the whole
variable, even inside a loop: the compiler can't check that the rest
gets written, and unwritten parts are garbage. `std.mem.zeroes(T)` gives
a zeroed value. At top level, a constant or a `static` needs a value
known at compile time: no code runs before `main` (as in Zig and Rust),
so compute anything else in `main`. Nothing is zero-initialized
implicitly.

## Integers and floats

```nox
# std := import("std.nox");
# using std.prelude;
# using std.testing;
#
test_literals := proc() -> Result(Error) {
    try expect(98_222 == 98222);
    try expect(0xff == 255 and 0o755 == 493 and 0b1111_0000 == 240);
    try expect(0x103.70p-5 == 8.107421875);
    try expect(1.5e3 == 1500.0);
    try expect(i8.min == -128 and u8.max == 255);
    return .ok;
};

test_conversions := proc() -> Result(Error) {
    a: u8 = 250;
    b: u16 = a;          // widening is implicit
    c: i32 = b;          // unsigned into a wider signed type too
    d := u8.from(c - 5); // anything else is explicit, and panics if it doesn't fit
    try expect(b == 250 and c == 250 and d == 245);
    e: f64 = f32.from(1.5);
    try expect(e == 1.5 and i32.from(e) == 1);   // floats truncate toward zero
    try expect(u8.truncate(0x1234) == 0x34);     // keeps the low bits
    g: f32 = d;          // an integer fits in a float that holds all its values
    try expect(g + 0.5 == 245.5);
    try expect(u32.bitcast(f32.from(1.0)) == 0x3f800000);   // same bits, another type
    return .ok;
};

test_shifts := proc() -> Result(Error) {
    x: u8 = 255;
    try expect(x << 1 == 254);   // bits shifted out are lost
    return .ok;
};
```

Integer overflow is an error: at compile time it doesn't compile, and at
run time it panics (`x: u8 = 255; x += 1;` panics). So do division by zero,
shifting by the bit width or more (`x << 8` for a `u8`), and `T.from(x)`
when `x` doesn't fit in `T`. Use `T.truncate` to keep the low bits on
purpose.

There are no wrapping operators. Wrapping and saturating arithmetic are
procedures in a namespace per mode, on every integer type:
`i32.wrapping.add(a, b)` (`add sub mul neg`) and `u8.saturating.sub(a, b)`
(`add sub mul shl`). `using` brings a namespace's names into scope, and
`with using ... { }` does it for one block only:

```nox
# std := import("std.nox");
# using std.prelude;
# using std.testing;
#
hash := proc(text: *str) -> u32 {
    h: u32 = 2166136261;
    using u32.wrapping;                       // until the end of the procedure
    for c: in text { h = mul(h ^ c*, 16777619) }
    return h;
};

distance := proc(x: f64, y: f64) -> f64 {
    with using std.math { // sqrt, cos, pi, ... only in here
        return sqrt(x * x + y * y);
    }
};

test_modes := proc() -> Result(Error) {
    try expect(u8.wrapping.add(250, 10) == 4 and u8.saturating.add(250, 10) == 255);
    try expect(hash("a"&) == 0xe40c292c);
    try expect(distance(3.0, 4.0) == 5.0);
    return .ok;
};
```

Untyped float constants are computed exactly and kept with `f128`
precision; a constant that doesn't fit its type (`x: f32 = 1e300`) is an
error.

## Arrays

```nox
std := import("std.nox");
using std.prelude;
using std.testing;

message := ['h', 'e', 'l', 'l', 'o'];

test_arrays := proc() -> Result(Error) {
    try expect(message.len == 5);
    sum: u32 = 0;
    for byte: in message {
        sum += u32.from(byte);
    }
    try expect(sum == 'h' + 'e' + 'l' * 2 + 'o');

    squares: [10]i32;          // undefined: filled by the loop
    for item: in squares mut&, i: i32 in 0.. {
        item* = i * i;
    }
    try expect(squares[9] == 81);

    zeros := [0].repeat(4);
    both := [1, 2].cat([3]);
    try expect(zeros.len == 4 and both.len == 3);

    inferred: [.]u8 = [1, 2, 3];
    try expect(inferred.len == 3);
    return .ok;
};

test_multidimensional := proc() -> Result(Error) {
    m := [
        [1.0, 0.0],
        [0.0, 1.0],
    ];
    try expect_equal(m[1], [0.0, 1.0]);
    for row: in m, r: in 0.. {
        for cell: in row, c: in 0.. {
            if r == c { try expect(cell == 1.0) }
        }
    }
    return .ok;
};

swizzle := proc(rgba: [4]u8) -> [4]u8 {
    (r:, g:, b:, a:) = rgba;
    return [b, g, r, a];
};

test_destructuring_arrays := proc() -> Result(Error) {
    try expect_equal(swizzle([255, 165, 0, 255]), [0, 165, 255, 255]);
    return .ok;
};
```

## Pointers and slices

`x&` takes a read-only pointer, `x mut&` a writable one, and `p*`
dereferences. Nothing is dereferenced or addressed for you: a field
through a pointer is `p*.x`, an element through a pointer to an array is
`ap*[1]`, and a method that takes `*Self` is called as `x&.m()`.

Pointer arithmetic (`p + n`, `p - q`, `<`) only exists on many-item
pointers `[*]T`, which `x[&]` gives (or `s.ptr` for a slice).

A slice `*[]T` is a pointer plus a length; `.len` and `.ptr` are its
properties. Indexing a slice (or a pointer to an array) gives a pointer
to the element; indexing an array gives the element itself, and iterating
follows the same rule, so iterating a slice is how you loop by reference.

`array[a..b]` is that part of the array itself: used as a value it is a
copy, and its address `array[a..b]&` (or `array&[a..b]`) is a slice.

```nox
std := import("std.nox");
using std.prelude;
using std.testing;

test_pointers := proc() -> Result(Error) {
    x: i32 = 1234;
    p := x&;
    try expect(p* == 1234 and p.type == *i32);
    y: i32 = 5678;
    q := y mut&;
    q* += 1;
    try expect(y == 5679);
    return .ok;
};

test_slices := proc() -> Result(Error) {
    array: [.]u8 = [1, 2, 3, 4, 5, 6];
    start: usize = 2;
    s := array mut&[start..4];
    try expect(s.len == 2 and s.type == *mut []u8);
    s[1]* += 10;
    try expect(array[3] == 14);
    for v: in s { v* = 0 }
    try expect(array[2] == 0);
    all := array&[..];
    try expect(all.len == 6);
    pair := array[4..6];        // a copy: a [2]u8
    pair[0] = 42;
    try expect(pair.type == [2]u8 and array[4] == 5);
    ap := array&;
    try expect(ap*[4] == 5 and ap[4]* == 5 and ap*.len == 6);
    array[0..2] = [9, 9];       // assigning to a range copies
    try expect(array[1] == 9);
    return .ok;
};

test_many_item_pointers := proc() -> Result(Error) {
    array := [1, 2, 3, 4];
    ptr := array[&];
    ptr += 1;
    try expect(ptr[0]* == 2);
    try expect(ptr - array[&] == 1 and ptr > array[&]);
    return .ok;
};
```

## Structs

```nox
std := import("std.nox");
using std.prelude;
using std.testing;

Vec3 := struct {
    x: f32,
    y: f32,
    z: f32 = 0.0,          // default value
};

Vec3.new := proc(x: f32, y: f32, z: f32) -> Self {
    return .{ x, y, z };
};

Vec3.dot := proc(self: Self, other: Self) -> f32 {
    return self.x * other.x + self.y * other.y + self.z * other.z;
};

// A method that changes its value takes a pointer. By convention the
// receiver is `self` when it's a copy and `this` when it's a pointer.
Vec3.scale := proc(this: *mut Self, k: f32) {
    this*.x *= k;
    this*.y *= k;
    this*.z *= k;
};

Vec3.zero := Self{ .x = 0.0, .y = 0.0 };

test_structs := proc() -> Result(Error) {
    a := Vec3.new(1.0, 2.0, 3.0);
    b: Vec3 = .{ .x = 1.0, .y = 1.0 };
    try expect(a.dot(b) == 3.0);
    try expect(Vec3.dot(a, b) == 3.0);
    a mut&.scale(2.0);
    try expect(a.z == 6.0);
    try expect(Vec3.zero.x == 0.0 and Vec3.size == 12);
    return .ok;
};

Node := struct {
    next: ?*Self,
    name: *str,
};

test_self_reference := proc() -> Result(Error) {
    a := Node{ .next = null, .name = "A"& };
    b := Node{ .next = a&, .name = "B"& };
    try expect(b.next?*.name[0]* == 'A');
    return .ok;
};

Bits := struct.packed { low: u4, high: u4 };

test_packed := proc() -> Result(Error) {
    try expect(Bits.size == 1);
    x: Bits = .{ .low = 1, .high = 2 };
    try expect(x == Bits{ 1, 2 });
    return .ok;
};

// As in Rust and Zig, a struct has no fixed layout: the compiler may
// reorder its fields to save padding. `struct.ordered` has C's layout.
Header := struct { tag: u8, size: u64, flags: u8 };
CHeader := struct.ordered { tag: u8, size: u64, flags: u8 };

test_layout := proc() -> Result(Error) {
    try expect(Header.size == 16 and CHeader.size == 24);
    return .ok;
};

test_tuples := proc() -> Result(Error) {
    t := (u32.from(1234), true, "hi"&);
    try expect(t.0 == 1234 and t.1 and t.len == 3);
    return .ok;
};
```

## Unions and switch

Unions are tagged. `.name` names a variant without a payload, and
`switch` must cover every variant. Every prong body is introduced by `do`,
and prongs simply follow each other, like `if { } else { }`.

```nox
std := import("std.nox");
using std.prelude;
using std.testing;

Shape := union {
    circle: f64,
    rect: struct { w: f64, h: f64 },
    empty:,
};

Shape.area := proc(self: Self) -> f64 {
    switch self {
        .circle => r: do { return 3.0 * r * r }
        .rect => r: do { return r.w * r.h }
        .empty do { return 0.0 }
    }
};

test_unions := proc() -> Result(Error) {
    s: Shape = .{ .rect = .{ 2.0, 3.0 } };
    try expect(s.area() == 6.0);
    e: Shape = .empty;
    try expect(e == .empty and e.area() == 0.0);
    s.circle = 1.0;                 // switch the active variant
    try expect(s.circle == 1.0);
    if s.circle => r: { try expect(r == 1.0) }
    return .ok;
};

test_modify_in_switch := proc() -> Result(Error) {
    s: Shape = .{ .circle = 1.0 };
    switch s {
        .circle mut& => r: do { r* = 5.0 }
        else { }
    }
    try expect(s.circle == 5.0);
    return .ok;
};

test_switch_values := proc() -> Result(Error) {
    a: u64 = 10;
    b:;
    switch a {
        1, 2, 3 do { b = 0 }
        5..=100 do { b = 1 }
        else { b = 9 }
    }
    try expect(b == 1);
    name: *str = "beta"&;
    n := 0;
    switch name {
        "alpha"& do { n = 1 }
        "beta"& do { n = 2 }
        else { n = 3 }
    }
    try expect(n == 2);
    return .ok;
};

Instruction := union { add:, mul:, end: };

evaluate := proc(stack_init: *[]i32, code: *[]Instruction) -> i32 {
    stack: [8]i32;
    sp: usize = 0;
    for v: in stack_init {
        stack[sp] = v*;
        sp += 1;
    }
    ip: usize = 0;
    // a labeled switch can jump to another prong with `continue`
    @vm switch code[ip]* {
        .add do {
            stack[sp - 2] = stack[sp - 1] + stack[sp - 2];
            sp -= 1;
            ip += 1;
            continue @vm code[ip]*;
        }
        .mul do {
            stack[sp - 2] = stack[sp - 1] * stack[sp - 2];
            sp -= 1;
            ip += 1;
            continue @vm code[ip]*;
        }
        .end do { return stack[sp - 1] }
    }
};

test_labeled_switch := proc() -> Result(Error) {
    program: [3]Instruction = [.mul, .add, .end];
    try expect(evaluate([7, 2, -3]&, program&) == 1);
    return .ok;
};
```

## Loops

```nox
std := import("std.nox");
using std.prelude;
using std.testing;

test_while := proc() -> Result(Error) {
    i: usize = 0;
    while i < 10 { i += 1 }
    try expect(i == 10);
    total := 0;
    with j := 0 while j < 5 {
        // `with` scopes j to the loop
        defer j += 1;
        total += j;
    }
    try expect(total == 10);
    return .ok;
};

test_for := proc() -> Result(Error) {
    items := [4, 5, 3, 4, 0];
    sum := 0;
    for value: in items {
        if value == 0 { continue }
        sum += value;
    }
    try expect(sum == 16);
    count: usize = 0;
    for a: in [1, 2, 3], b: in [4, 5, 6] {
        // lockstep, stops at the shortest
        count += usize.from(a + b);
    }
    try expect(count == 21);
    down: [4]usize;
    n: usize = 0;
    for i: in 0..10 by -3 {
        down[n] = i;
        n += 1;
    }
    try expect(down[0] == 9 and down[3] == 0);
    last := 0;
    for value: in items by -2 { last = last * 10 + value }     // 0, 3, 4
    try expect(last == 34);
    return .ok;
};

test_labels := proc() -> Result(Error) {
    count := 0;
    @outer for _ in 0..5 {
        for _ in 0..5 {
            count += 1;
            continue @outer;
        }
    }
    try expect(count == 5);
    return .ok;
};

static left: u32 = 0;

countdown := proc() -> ?u32 {
    if left == 0 { return null }
    left -= 1;
    return left;
};

test_while_optional := proc() -> Result(Error) {
    left = 3;
    sum: u32 = 0;
    while countdown()? => v: { sum += v }
    try expect(sum == 3);
    return .ok;
};
```

Two operators in that loop mean the same thing everywhere in Nox. `:`
declares: `for i: in` and `=> v:` make a new variable, while `for i in`
and `=> v` assign one that already exists. And `=>` is the right
assignment: `countdown()? => v:` puts the value in `v` *if there is one*,
and is itself a `bool` saying whether there was, which is why it works as
the condition of `while` and `if`.

```nox
std := import("std.nox");
using std.prelude;
using std.testing;

test_existing_variables := proc() -> Result(Error) {
    i: usize = 0;
    for i in 0..10 {
        if i == 4 { break }
    }
    try expect(i == 4);             // the loop assigned the outer `i`
    found: i32 = -1;
    items := [3, 8, 5];
    hit := items[1] => found;       // an existing variable, and a bool
    try expect(hit and found == 8);
    try expect(!(items[7] => found) and found == 8);
    return .ok;
};
```

## Optionals and errors

Errors work as in Rust: a fallible procedure returns `Result(E, T)`, a
union of `ok: T` and `err: E`, where the error type `E` is usually a union
of the ways it can fail. `try` returns the error to the caller, converting
it when the caller's error union has a variant holding it.
`std.Error` is a ready-made union of every error of the standard
library; `e.describe()` says what one means in a few words.

```nox
std := import("std.nox");
using std.prelude;
using std.testing;

ParseError := union {
    empty:,
    bad_digit: u8,
};

parse_digit := proc(c: u8) -> Result(ParseError, u8) {
    if c < '0' or c > '9' {
        return .{ .bad_digit = c };
    } // an `err`
    return c - '0';                                          // an `ok`
};

parse_u64 := proc(s: *str) -> Result(ParseError, u64) {
    if s.len == 0 { return .empty }
    n: u64 = 0;
    for c: in s {
        d := try parse_digit(c*);  // returns the error if there is one
        n = n * 10 + d;
    }
    return n;
};

ConfigError := union {
    parse: ParseError,             // `try` wraps a ParseError into this variant
    too_large: u64,
};

read_port := proc(s: *str) -> Result(ConfigError, u16) {
    n := try parse_u64(s);
    if n > 65535 {
        return .{ .too_large = n };
    }
    return u16.from(n);
};

test_try := proc() -> Result(Error) {
    try expect(parse_u64("1234"&).ok orelse 0 == 1234);   // `orelse` binds tighter than `==`
    r := parse_u64("12x4"&);
    try expect(r == .err);
    if r.err => e: { try expect(e.bad_digit == 'x') }
    v := r.ok orelse 0;
    try expect(v == 0);
    try expect(read_port("8080"&).ok orelse 0 == 8080);
    if read_port(""&).err => e: { try expect(e == .parse and e.parse == .empty) }
    try expect(read_port("70000"&) == .err);
    missing: Result(Error, i32) = .{ .os = .not_found };
    if missing.err => e: {
        try expect(e.describe().eq("not found"&));
    }
    return .ok;
};

find := proc(items: *[]i32, x: i32) -> ?usize {
    for it: in items, i: in 0.. {
        if it* == x { return i }
    }
    return null;
};

test_optionals := proc() -> Result(Error) {
    items := [5, 7, 9];
    try expect(find(items&, 9)? == 2);
    try expect(find(items&, 4) == null);
    if find(items&, 7)? => i: { try expect(i == 1) }
    i := find(items&, 4)? orelse 99;
    try expect(i == 99);
    p: ?*i32 = null;
    try expect((?*i32).size == (*i32).size);   // optional pointers use NULL
    x: i32 = 1;
    p = x&;
    try expect(p?* == 1);
    return .ok;
};
```

## Defer

```nox
std := import("std.nox");
print := std.print;

work := proc(fail: bool) -> std.Result(std.Error) {
    print("open ");
    @cleanup defer print("rollback ");
    defer print("close ");
    if fail { return .{ .os = .input_output } }
    break @cleanup;              // cancels the labeled defer
    print("commit ");
    return .ok;
};

main := proc() {
    defer print("\n");
    _ = work(true);
    print("| ");
    _ = work(false);
};
```

```output
open close rollback | open commit close 
```

Defers run in reverse order when their block exits: at its end, or by
`return`, `break`, `continue` or `try`.

## Procedures

```nox
std := import("std.nox");
using std.prelude;
using std.testing;

add := proc(a: i8, b: i8 = 1) -> i8 {
    return a + b;
};

apply := proc(f: proc(i8, i8) -> i8, x: i8, y: i8) -> i8 {
    return f(x, y);
};

fib := proc(n: u64) -> u64 {
    return n if n < 2 else fib(n - 1) + fib(n - 2);
};

test_procedures := proc() -> Result(Error) {
    try expect(add(2) == 3);
    try expect(apply(add, 5, 6) == 11);
    try expect(apply(proc(a:, b:) -> { return a - b }, 5, 6) == -1);
    op := add&;                 // a *proc(i8, i8) -> i8
    try expect(op*(1, 2) == 3);
    try expect(fib(20) == 6765);
    return .ok;
};
```

A procedure, like a type, only exists at compile time: a parameter of
type `proc(...)` (as in `apply`) takes its argument at compile time. A
procedure pointer `*proc(...)` can also live at run time; get one with
`f&` and call through it with `p*(...)`, never `p(...)`.

A procedure written inside another can use its local variables: it's a
closure, which reaches them by reference while the outer procedure runs.
It can be called there or passed to a `proc(...)` parameter, but it has
no address, so it can't be stored, returned or handed to a thread, and
nothing is allocated for it.

## Generics and compile time

Types are values of type `type`. A procedure returning `type` runs at
compile time, and so does any procedure whose result is needed there.
`with T: type { ... }` declares generic procedures and methods, and `T` is
inferred from the arguments. The `require(...)` calls in a `with` block
are guards, checked for every instance.

```nox
std := import("std.nox");
using std.prelude;
using std.testing;

Stack := proc(T: type, N: usize) -> type {
    return struct {
        elems: [N]T = [0].repeat(N),   // fields without a default must be set in every literal
        len: usize = 0,
    };
};

with T: type, N: usize {
    Stack(T, N).push := proc(this: *mut Self, x: T) -> bool {
        if this*.len == N { return false }
        this*.elems[this*.len] = x;
        this*.len += 1;
        return true;
    };

    Stack(T, N).pop := proc(this: *mut Self) -> ?T {
        if this*.len == 0 { return null }
        this*.len -= 1;
        return this*.elems[this*.len];
    };
}

with T: type {
    max := proc(a: T, b: T) -> T {
        return a if a > b else b;
    };
}

with T: type {
    require(T.kind == .int);      // guards: `negate(1.5)` doesn't compile,
    require(T.supports(.neg));    // and neither does `negate(u8.from(1))`
    negate := proc(x: T) -> T {
        return -x;
    };
}

cube := proc(x: i64) -> i64 { return x * x * x };
CUBE_3 := cube(3);                // run by the compiler

Endian := union { little:, big: };

swap := proc(x: u32, e: compl Endian) -> u32 {
    switch e {
        // known at compile time: only one prong is compiled
        .little do { return x }
        .big do { return (x >> 24) | ((x >> 8) & 0xff00) | ((x << 8) & 0xff0000) | (x << 24) }
    }
};

test_generics := proc() -> Result(Error) {
    s: Stack(u8, 2) = .{ };
    try expect(s mut&.push(1) and s mut&.push(2) and !s mut&.push(3));
    try expect(s mut&.pop()? == 2);
    try expect(Stack(u8, 2) == Stack(u8, 2));
    try expect(max(3, 9) == 9 and max(2.5, 1.5) == 2.5);
    try expect(negate(i8.from(4)) == -4);
    try expect(swap(0x11223344, .big) == 0x44332211);
    buffer: [CUBE_3]u8;
    try expect(buffer.len == 27);
    return .ok;
};
```

A statement at the top level, outside any procedure, runs at compile time:
it is the place for checks about the program itself.

```nox
std := import("std.nox");

Header := struct.ordered { magic: u32, size: u32 };
std.assert(Header.size == 8);    // the build stops if this fails

main := proc() { };
```

The compiler can also read files: `builtin.read_file("table.txt")` gives
the file's text as a `str` (a `[]u8` when it isn't UTF-8), read at compile time, relative to the file
that calls it. And `builtin.assemble(text)` at the top level adds global
assembly to the program; its procedures are declared with `extern`:

<!-- fragment -->
```nox
Builtin := import("builtin");
Builtin.assemble(Builtin.read_file("start.s"));
extern fast_add: proc(a: u64, b: u64) -> u64;
```

An assembly file can also be given on the command line instead:
`nox build main.nox start.s` assembles it and links it in (`.S` files go
through the C preprocessor first). The `extern` declarations are the same.

Inside a procedure, `builtin.assemble` puts instructions in the
procedure's own code instead: inputs in registers named by a literal's
fields, outputs as a struct (x86-64 here, so the block isn't run):

<!-- fragment -->
```nox
Builtin := import("builtin");

in8 := proc.inline(port: u16) -> u8 {
    return Builtin.assemble("inb %dx, %al", .{ .dx = port }, struct { al: u8 }).al;
};
```

A name that isn't a register, written `%[name]` in the text, gets a
register the compiler picks; a fourth argument lists the registers the
text changes (the language reference has the rules).

## Methods on builtin types

Every number type has its operators as methods, named as in `T.supports`:
`a.add(b)`, `a.neg()`, `a.bit_xor(b)`, `a.shl(n)`, `a.eq(b)`, and
`a.order(b)`, which gives a `builtin.Order` (`.less`, `.equal`, `.greater`).
They are written in Nox, once for every type (`lib/builtin.nox`), and a
type has a method exactly when it supports the operator: `u8` has no
`neg`. Generic code can call them on any `T`.

A builtin type's name can't be declared again (`i32 := 5;` is an error),
but you can add methods to it. They are visible only where you added them,
and they travel with the type: a file that writes `i32.clamp := ...` has
its own `i32`, which it can `export`, and another file gets the extended
one with `i32 := import("that_file").i32;` (or `using import("that_file");`).

```nox
std := import("std.nox");
using std.prelude;
using std.testing;

i32.clamp := proc(self: Self, lo: Self, hi: Self) -> Self {
    return lo if self < lo else hi if self > hi else self;
};

sum := proc(T: type, xs: *[]T) -> T {
    total: T = 0;
    for x: in xs { total = total.add(x*) }
    return total;
};

test_methods := proc() -> Result(Error) {
    a: i32 = 7;
    try expect(a.add(3) == 10 and i32.mul(a, 2) == 14 and a.order(9) == .less);
    try expect(i32.has.decl("neg") and !u8.has.decl("neg"));
    try expect(a.clamp(0, 5) == 5 and !i64.has.decl("clamp"));
    data: [3]u16 = [1, 2, 3];
    try expect(sum(u16, data&[..]) == 6);
    return .ok;
};
```

Wrapping and saturating arithmetic live in a namespace per mode instead:
`i32.wrapping.add(a, b)`, `u8.saturating.sub(a, b)` (see Integers and floats).

### Guards

Generic code works without saying what it needs, but then a wrong type
fails somewhere inside it. Good practice is to start each `with T: type`
block, and each procedure returning a type, with **guards**, wherever the
body would otherwise fail (a `/` on a type without it, say). A guard is
`require(ok)`, which stops compilation at the caller's line when `ok` is
false. `ok` is an ordinary compile-time `bool`, usually built from
**predicates**: questions with a `bool` answer known at compile time.
Every type answers the standard ones: `T.is` tells what it is (kinds such
as `T.is.integer()` and `T.is.struct()`, and traits such as
`T.is.arithmetic()`, the methods `add`, `sub`, `mul`, `div`: `proc(T, T)
-> T`), and `T.has` checks one member by name and signature
(`T.has.method("area", proc(T) -> f64)`, `T.has.field("x", f32)`). Your
own traits are procedures made of these:

```nox
std := import("std.nox");
using std.prelude;
using std.testing;

shape := proc(T: type) -> bool {
    return T.has.method("area", proc(T) -> f64);
};

with T: type {
    require(shape(T));

    total_area := proc(shapes: *[]T) -> f64 {
        total := 0.0;
        for s: in shapes { total += s*.area() }
        return total;
    };
}

Square := struct { side: f64 };
Square.area := proc(self: Self) -> f64 { return self.side * self.side; };

Table := proc(T: type, N: compl usize) -> type {
    require(T.is.number());
    require(N > 0, "a Table has at least one row");
    return struct { rows: [N]T };
};

test_guards := proc() -> Result(Error) {
    squares := [Square{ 1.0 }, Square{ 2.0 }];
    try expect(total_area(squares&[..]) == 5.0);
    t: Table(f32, 2) = .{ .rows = [1.0, 2.0] };
    try expect(t.rows[1] == 2.0 and (*str).is.hashable() and !shape(i32));
    return .ok;
};
```

With circles whose `area` takes `*Self`, `total_area(circles)` stops at
that call and explains itself, down to the signature that didn't match:

```text
error: 'total_area' can't be used with T = Circle: `shape(T)` is false
note: because `Circle.has.method("area", proc(Circle) -> f64)` is false
note: because `same_type(proc(*Circle) -> f64, proc(Circle) -> f64)` is false
note: required at shapes.nox:8:5
```

## Reflection

`x.type` is the type of any value, and a type is a value with properties
(`name`, `size`, `bits`, `fields`, `variants`, ...). A loop over a
compile-time list such as `T.fields` is unrolled, so each copy of the body
knows its field: `f.get(x)` reads that field of `x`.

```nox
std := import("std.nox");

Point := struct { x: i32, y: f64 = 0.5, name: *str = "p"& };

// Prints any struct, field by field.
with T: type {
    describe := proc(value: T) {
        std.print(f"{T.name} \{");
        for f: in T.fields {
            std.print(f" {f.name} = {f.get(value)}");
        }
        std.println(" }");
    };
}

main := proc() {
    p := Point{ .x = 3 };
    describe(p);
    std.println(f"{p.x.type} has {p.x.type.bits} bits, {p.type} takes {p.type.size} bytes");
};
```

```output
Point { x = 3 y = 0.5 name = p }
i32 has 32 bits, Point takes 32 bytes
```

## Memory

Memory is allocated through an `std.mem.Allocator`, passed to whatever
needs it (as in Zig). `std.heap` has `allocator` (std's own heap, no C
library needed), `c_allocator` (malloc),
`FixedBufferAllocator` (allocations from a buffer you own),
`ArenaAllocator` (everything is freed at once) and `DebugAllocator`
(wraps another one, catches double frees and reports leaks).
`std.testing.allocator` fails a test that leaks.

```nox
std := import("std.nox");
mem := std.mem;
using std.prelude;
using std.testing;

// A copy of `s` with its letters in upper case.
upper := proc(a: mem.Allocator, s: *str) -> Result(mem.AllocError, *mut str) {
    out := try a.dupe_str(s);
    out.to_upper_ascii();
    return out;
};

test_allocators := proc() -> Result(mem.AllocError) {
    a := std.testing.allocator;
    loud := try upper(a, "hello"&);
    defer a.free(loud);
    std.assert(loud.eq("HELLO"&));

    buffer: [16]u8;
    fixed := std.heap.FixedBufferAllocator.new(buffer mut&[..]);
    small := fixed mut&.allocator();
    _ = try upper(small, "12345678"&);
    std.assert(upper(small, "123456789"&) == .err);   // doesn't fit anymore

    arena := std.heap.ArenaAllocator.new(a);
    defer arena mut&.drop();                        // frees all of it
    many := arena mut&.allocator();
    for i: in 0..100 {
        n := try many.create(u64);
        n* = i;
    }
    return .ok;
};
```

## Collections, text and files

The containers follow the same rule: they don't keep an allocator, each
call that may allocate takes one. `List(T)` is a growable array,
`HashMap(K, V)` maps keys to values (strings compare by contents, with
nothing to write), and `String` is growable text that is always valid
UTF-8 (`s.text` is its text, a `*mut str`). They are in `std.prelude`.

`std.Error` holds any error of the library, so `try` works
on all of them in a procedure returning `Result(Error, T)`.

```nox
std := import("std.nox");
using std.prelude;
using std.testing;

test_collections := proc() -> Result(Error) {
    a := allocator;
    primes: List(u32) = .{ };
    defer primes mut&.drop(a);
    for n: u32 in 2..30 {
        prime := true;
        for p: in primes.elems {
            if n % p* == 0 { prime = false }
        }
        if prime { try primes mut&.append(a, n) }
    }
    try expect_equal(primes&.len(), 10);

    colors: HashMap(*str, u32) = .{ };
    defer colors mut&.drop(a);
    try colors mut&.put(a, "red"&, 0xff0000);
    try colors mut&.put(a, "teal"&, 0x008080);
    try expect_equal(colors&.get("teal"&), 0x008080);

    greeting := try String.from(a, "Grüße"&);
    defer greeting mut&.drop(a);
    try greeting mut&.print(a, f", {primes.elems[9]*}!");
    try expect_equal_strings("Grüße, 29!"&, greeting.text);
    try expect_equal(greeting&.count_chars(), 10);       // 11 bytes
    return .ok;
};
```

Files are read and written through readers and writers, as in Zig: a `Writer` or a
`Reader` is a struct holding a buffer and a table of procedures, so the
same code writes to a file, to memory (`std.io.Allocating`) or to a
fixed buffer. Writing goes to the buffer until it is full; `flush` sends
the rest.

Everything that waits for the outside world (files, sleeping, processes,
the network) takes a `Stream`, which decides how waiting happens:
`std.Stream.blocking()` does one thing at a time in this thread, and
`std.stream.Threaded` runs tasks started with `s.async(...)` on threads.
The code taking `s` is the same either way.

```nox
std := import("std.nox");
using std.prelude;

main := proc() -> Result(Error) {
    s := std.Stream.blocking();
    path := "notes.txt"&;
    {
        file := try std.fs.File.create(s, path);
        defer file.close(s);
        buffer: [256]u8;
        fw := file.writer(s, buffer mut&);    // keep it in place: `fw.writer` finds the file next to it
        w := fw.writer mut&;
        for i: in 1..=3 {
            try w.print(f"note {i}\n");
        }
        try w.flush();
    }
    {
        file := try std.fs.File.open(s, path);
        defer file.close(s);                  // closed at the end of the block, before the delete
        buffer: [256]u8;
        fr := file.reader(s, buffer mut&);
        while (try fr.reader mut&.take_line())? => line: {
            println(f"read: {line#s}");             // bytes from the file, shown as text
        }
    }
    try std.fs.delete_file(s, path);         // Windows won't delete a file that is open
    return .ok;
};
```

```output
read: note 1
read: note 2
read: note 3
```

## Modules

`import` is a procedure, `proc(path: str) -> namespace`, run at compile
time: it loads a file relative to the importing one (or from `lib/`) and
returns it as a `namespace`.
A file shares only what it lists in its one `export { ... }`; a file
without that list can't be imported. `namespace { ... }` groups declarations,
and `using` makes a namespace's members visible (in this file only).

```nox
std := import("std.nox");
using std.math;

Geometry := namespace {
    circle_area := proc(r: f64) -> f64 { return pi * r * r };
};

main := proc() {
    std.println(floor(Geometry.circle_area(1.0) * 100.0) / 100.0);
};
```

```output
3.14
```

`import("c")` holds C's types for `extern` declarations: `c.int`,
`c.long`, `c.double`, `c.size_t`, ... Each is its own type, with the size
of the C type on the target (`c.long` is 64 bits, or 32 on Windows).
Implicit conversions only rely on what C guarantees everywhere: an `i16`
converts to `c.int`, but an `i32` needs `c.int.from(x)`, since `int` may be
16 bits on another target.

```nox
std := import("std.nox");
c := import("c");
extern abs: proc(x: c.int) -> c.int;

main := proc() {
    std.println(abs(-42));
};
```

```output
42
```

A C function with a variable number of arguments ends its parameters with
`..`. Only C functions can: a Nox procedure never does. What goes in the
`..` must be something C understands there: numbers, bools and pointers
(a C string is `"text\x00"&.ptr`).

`extern` works the other way too: `extern name := proc ...` defines a C
function named `name`, for C code to call. `nox build lib.nox --lib` (or
`--shared`) makes a library of them.

```nox
c := import("c");
extern printf: proc(format: [*]u8, ..) -> c.int;

// C code can call this one: `int guide_area(int, int);`
extern guide_area := proc(w: c.int, h: c.int) -> c.int {
    return c.int.from(i32.from(w) * i32.from(h));
};

main := proc() {
    _ = printf("%d cm2, %s\n\x00"&.ptr, guide_area(6, 7), "from printf\x00"&.ptr);
};
```

```output
42 cm2, from printf
```

Rather than declaring C functions one by one, import their header:
`import("stdio.h")` translates it (with the C compiler's help) into a
namespace of functions, structs, constants and macros. A header of your own
works the same way, and its `.c` file goes on the command line:
`nox run main.nox shapes.c`.

```nox
stdio := import("stdio.h");
math := import("math.h");

main := proc() {
    _ = stdio.printf("sqrt(2) = %.4f, pi = %.4f\n\x00"&.ptr, math.sqrt(2.0), math.M_PI);
};
```

```output
sqrt(2) = 1.4142, pi = 3.1416
```

## Building

`nox build -O MODE` picks one of four build modes (Zig's): `debug` (the
default), `safe` (optimized, checks kept), `fast` (optimized, no checks:
breaking the rules is undefined behavior) and `small` (like `fast`, for
size).
`builtin.set_runtime_safety(false)` drops the checks for one block, and
`true` brings them back.

`--target ARCH-OS` builds for another machine (`x86_64-windows`,
`aarch64-linux`, `wasm32-wasi`, ...). For those three and `x86_64-linux` a
program that uses no C needs nothing else, the others a C compiler for that
machine. `builtin.mode` and
`builtin.target` tell the code what it is built for, at compile time, so
only the matching branch is compiled:

```nox
std := import("std.nox");
builtin := import("builtin");

main := proc() {
    if builtin.target.os == .windows {
        std.println("built for Windows");
    } else {
        std.println(f"built for {builtin.target.os}, {builtin.target.pointer_bits}-bit pointers");
    }
    if builtin.mode == .debug {
        std.println("with every check");
    }
};
```

Warnings point at code that is legal but probably wrong: a value computed
and thrown away (`f();` where `f` returns something; `_ = f();` says it is
on purpose), a local, an import or a top-level declaration that is never
used (unless its name starts with `_`, or the file exports it), and code
after a `return`. They don't stop the build.

`run` and `test` also work for another target when an emulator can run
the program: `wine` for Windows, `qemu-aarch64` and its siblings for Linux
on other CPUs.

When `main` returns an error in a `debug` or `safe` build, the error comes with
its **error return trace**: where it was returned, then each `try` that
passed it on.

```text
error: .parse_int(.empty)
error return trace:
    at parse.nox:16:9
    at parse.nox:23:10
    at parse.nox:28:9
```

## Testing

`nox test file.nox` runs every top-level procedure whose name starts
with `test` (`--filter text`: those whose name contains it). A test fails
when it returns an error, or when it doesn't free what it allocated with
`std.testing.allocator`; it is skipped when it returns
`std.testing.skip("why"&)`. Safety checks such as
bounds, null unwraps, inactive union variants, integer overflow and
division by zero stop the program with a panic.
