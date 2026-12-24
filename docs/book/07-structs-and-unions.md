# 7. Structs, unions and tuples

Your own types come in two shapes: a **struct** holds several values at
once, a **union** holds one of several. Nox has no classes, no
inheritance and no separate `enum`: a union whose variants carry nothing
*is* an enum. With structs, unions, methods and the compile-time
machinery of Part III, that turns out to be enough.

## Structs

```nox
std := import("std.nox");
using std.prelude;
using std.testing;

Rect := struct {
    x: f64 = 0.0,                     // fields may have defaults
    y: f64 = 0.0,
    w: f64,
    h: f64,
};

Rect.area := proc(self: Self) -> f64 {
    return self.w * self.h;
};

Rect.contains := proc(self: Self, px: f64, py: f64) -> bool {
    return px >= self.x and px < self.x + self.w and py >= self.y and py < self.y + self.h;
};

Rect.unit := Self{ .w = 1.0, .h = 1.0 };   // an associated constant

test_structs := proc() -> Result(Error) {
    a := Rect{ .w = 4.0, .h = 2.0 };          // named fields; x and y take their defaults
    b: Rect = .{ .x = 1.0, .w = 3.0, .h = 3.0 };   // `.{ }`: the type comes from the context
    c := Rect{ 0.0, 0.0, 2.0, 2.0 };          // positional, in declaration order
    try expect(a.area() == 8.0 and b.contains(2.0, 2.0) and !c.contains(2.0, 0.0));
    try expect(Rect.unit.area() == 1.0);
    try expect(a == Rect{ .w = 4.0, .h = 2.0 });   // field by field
    return .ok;
};
```

A literal must give every field that has no default; a missing one is an
error, never a zero. `.{ ... }` is the literal without its type name,
taken from where it goes: a declared variable, a parameter, a return
value. It's the form you'll write most.

Declarations attached to a type (`Rect.area`, `Rect.unit`) aren't stored
in its values: they're methods, constants, and nested types, reachable
through the type's name. A struct can refer to itself through a pointer:
`Node := struct { value: i32, next: ?*Node }`.

### Layout

The compiler may **reorder** a struct's fields to waste less space on
padding (today: largest alignment first), as Rust and Zig do. When the
layout matters (a file format, a C struct, hardware registers), say so:

```nox
std := import("std.nox");
using std.prelude;
using std.testing;

Loose := struct { tag: u8, size: u64, flags: u8 };          // reordered: 16 bytes
Ordered := struct.ordered { tag: u8, size: u64, flags: u8 };  // C's layout: 24 bytes
Flags := struct.packed { read: bool, write: bool, mode: u6 };  // bits, in order: 1 byte

test_layout := proc() -> Result(Error) {
    try expect(Loose.size == 16 and Ordered.size == 24 and Flags.size == 1);
    f := Flags{ .read = true, .write = false, .mode = 5 };
    try expect(u8.bitcast(f) == 0b0001_0101);   // read is bit 0, write bit 1, mode bits 2 to 7
    return .ok;
};
```

`struct.ordered` keeps declaration order with C's padding, and
`struct.packed` packs fields bit by bit, which makes bit fields and
protocol headers easy. A field (or variable) can ask for more alignment
with `align(N)`: `buffer: align(64) [256]u8`.

### Embedding with `using`

A field marked `using` lends its own fields to the struct holding it:

```nox
std := import("std.nox");
using std.prelude;
using std.testing;

Position := struct { x: f32, y: f32 };
Entity := struct { id: u32, using position: Position };

test_embedding := proc() -> Result(Error) {
    e := Entity{ .id = 1, .position = .{ 3.0, 4.0 } };
    try expect(e.x == 3.0 and e.position.y == 4.0);   // e.x is e.position.x
    return .ok;
};
```

It's composition with a shortcut, not inheritance: `Entity` isn't a
`Position`, and a procedure taking a `Position` needs `e.position`.

The fields of a `union.raw`, C's union, can be `using` as well. That is how
an imported C header shows a struct without a name inside a union:
`LARGE_INTEGER` from `windows.h` has `li.LowPart`, as in C.

## Tuples

A tuple is a struct without field names: `(1, "x"&, true)` is a
`(i32, *str, bool)`. Its items are `t.0`, `t.1`, ..., and `t.len` is how
many there are. Tuples are for returning several values and for small
groupings that don't deserve a name; past three items, a struct with
named fields is usually clearer.

```nox
std := import("std.nox");
using std.prelude;
using std.testing;

div_mod := proc(a: u32, b: u32) -> (u32, u32) {
    return (a / b, a % b);
};

test_tuples := proc() -> Result(Error) {
    (q:, r:) = div_mod(17, 5);
    try expect(q == 3 and r == 2);
    t := div_mod(9, 4);
    try expect(t.0 == 2 and t.1 == 1 and t.len == 2);
    return .ok;
};
```

## Unions

A union value is exactly one of its *variants*. Each variant has a name
and, optionally, a payload:

```nox
std := import("std.nox");
using std.prelude;
using std.testing;

Shape := union {
    circle: f64,                              // the radius
    rect: struct { w: f64, h: f64 },
    point:,                                   // no payload
};

Shape.area := proc(self: Self) -> f64 {
    switch self {
        .circle => r: do { return 3.14159 * r * r }
        .rect => r: do { return r.w * r.h }
        .point do { return 0.0 }
    }
};

test_unions := proc() -> Result(Error) {
    shapes: [3]Shape = [.{ .circle = 1.0 }, .{ .rect = .{ 2.0, 5.0 } }, .point];
    total := 0.0;
    for s: in shapes { total += s.area() }
    try expect(total > 13.14 and total < 13.15);

    s := shapes[1];
    try expect(s == .rect and s.rect.h == 5.0);   // test the variant, read the payload
    s.circle = 2.0;                               // switch to another variant
    try expect(s == .circle and s.tag_name().eq("circle"&));
    return .ok;
};
```

- `.{ .circle = 1.0 }` makes a variant with its payload; `.point` one
  without.
- `u == .rect` tests which variant is active.
- `u.rect` reads the payload, and **panics if another variant is
  active**: a union never lets you read the wrong thing by accident.
  `if u.rect => r: { }` reads it only if it's there (chapter 8 generalizes
  that).
- `u.circle = 2.0` makes `circle` the active variant.
- A `switch` on a union must name every variant, or have an `else`. Add a
  variant to `Shape`, and every `switch` that forgot it stops compiling:
  the compiler finds every place to update.

`=> r:` in a prong declares `r` holding the payload, a copy. Write
`.circle mut& => r: do { r* *= 2.0 }` to get a pointer and change the
payload in place, and `.pair => (a:, b:) do { }` to take a tuple (or
array, or struct) payload apart into several names.

There are two ways to write a variant with its payload, and they mean the
same thing:

```nox
std := import("std.nox");
using std.prelude;
using std.testing;

Shape := union {
    circle: struct { radius: f64 },
    rect: struct { w: f64, h: f64 },
    point:,
};

test_making_variants := proc() -> Result(Error) {
    a: Shape = .{ .circle = .{ .radius = 2.0 } };   // the variant, named
    b: Shape = .{ .radius = 2.0 };                   // the only variant with a `radius`
    try expect(a == b);
    return .ok;
};
```

The second form works because a value converts into a union when exactly
one variant can take it, the same rule that makes `return 42;` an `ok` in
a procedure returning a `Result`. When two variants could take it, the
compiler asks you to name one.

### Unions as enums

A union whose variants carry nothing is what other languages call an
enum, and works the same way:

```nox
std := import("std.nox");
using std.prelude;
using std.testing;

Direction := union { north:, east:, south:, west: };

Direction.turn_right := proc(self: Self) -> Self {
    switch self {
        .north do { return .east }
        .east do { return .south }
        .south do { return .west }
        .west do { return .north }
    }
};

Color := union.tag(u32) { red: = 0xff0000, green: = 0x00ff00, blue: = 0x0000ff };

test_enums := proc() -> Result(Error) {
    d: Direction = .north;
    try expect(d.turn_right().turn_right() == .south);
    try expect(Color.tag_of(.blue) == 0xff and Color.tag_type == u32);
    return .ok;
};
```

`union.tag(u32) { ... }` chooses the tag's integer type and, with
`= value`, each variant's tag: what a C enum or a protocol's message
codes need. `Color.tag_of(c)` is the tag of a value (`Color.tag_of(.blue)`, of a
variant). Variants are always written `.blue` (`Color{ .blue }` where nothing gives the type), never `Color.blue`: they
belong to values, not to the type, so like struct fields they can have
any name but `type` (`size`, `kind` or `tag` included). Those often get new values later, which an older program
must still carry: `union.open(u8) { ... }` is every `u8`, some of them
named. `Kind.from(n)` takes any `u8`, a `switch` on one needs an
`else` (unless it names every value: four names for a `union.open(u2)`),
and a value it doesn't name prints as its number (`.<9>`):

```nox
std := import("std.nox");
using std.prelude;
using std.testing;

Kind := union.open(u8) { text:, image: = 4, audio: };

test_open := proc() -> Result(Error) {
    k := Kind.from(9);                   // from a file: not one we know
    try expect(k != .text and Kind.tag_of(k) == 9 and Kind.from(5) == .audio);
    return .ok;
};
```

`union.raw { }` is a C union, with no tag at all; reading it
is unchecked, and it's for talking to C (chapter 17).

## Putting it together: a tiny expression evaluator

Unions make tree-shaped data natural. Here a union points at its
children, stored in an array the caller provides:

```nox
std := import("std.nox");
using std.prelude;
using std.testing;

Expr := union {
    num: f64,
    add: (usize, usize),                     // indices of the two operands
    mul: (usize, usize),
    neg: usize,
};

eval := proc(nodes: *[]Expr, i: usize) -> f64 {
    switch nodes[i]* {
        .num => n: do { return n }
        .add => ab: do { return eval(nodes, ab.0) + eval(nodes, ab.1) }
        .mul => ab: do { return eval(nodes, ab.0) * eval(nodes, ab.1) }
        .neg => a: do { return -eval(nodes, a) }
    }
};

test_eval := proc() -> Result(Error) {
    // -(2 + 3) * 4
    nodes: [6]Expr = [
        .{ .num = 2.0 },
        .{ .num = 3.0 },
        .{ .add = (0, 1) },
        .{ .neg = 2 },
        .{ .num = 4.0 },
        .{ .mul = (3, 4) },
    ];
    try expect(eval(nodes&, 5) == -20.0);
    return .ok;
};
```

Indices instead of pointers is a common low-level trick: the nodes can be
copied, saved and loaded without fixing up addresses.

## Exercises

1. Add `triangle: struct { base: f64, height: f64 }` to `Shape`. Compile
   before writing its `area` prong and read the error.
2. Give `Expr` a `sub` variant and a `print(nodes, i)` procedure that
   writes the expression with parentheses.
3. Make `Rect.grow := proc(this: *mut Self, by: f64)` that grows the
   rectangle in every direction. Check that `Rect.unit` is unchanged
   afterwards. Why is it?
