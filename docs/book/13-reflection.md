# 13. Reflection

A type is a value the compiler knows everything about: its size, its
fields, their names and types, its variants, its methods. **Reflection**
is reading that information in code. Since it happens at compile time,
it costs nothing at run time: a loop over a struct's fields is unrolled
into one piece of code per field, as if you'd written them by hand.

## What a type knows

```nox
std := import("std.nox");
using std.prelude;
using std.testing;

Packet := struct { id: u32, payload: *str, urgent: bool = false };
Status := union { idle:, busy: u32, failed: *str };

test_properties := proc() -> Result(Error) {
    x: i16 = -3;
    try expect(x.type == i16 and i16.bits == 16 and i16.signed and i16.min == -32768);
    try expect(Packet.kind == .struct and Packet.fields.len == 3);
    try expect(Packet.fields[2].name&.eq("urgent"&) and Packet.fields[2].has_default);
    try expect(Status.kind == .union and Status.variants[1].value_type == u32);
    try expect((?*u8).child == *u8 and ([4]f32).len == 4 and ([4]f32).child == f32);
    try expect((*mut u8).mutable and !(*u8).mutable);
    try expect(Packet.name&.eq("Packet"&));
    return .ok;
};
```

Every type has `name`, `size`, `align` and `kind` (a `builtin.TypeKind`:
`.int`, `.float`, `.char`, `.struct`, `.union`, `.pointer`, ...). The rest depends
on the kind:

| Property | Of | Gives |
|---|---|---|
| `bits`, `signed` | integers, floats | |
| `min`, `max` | integers | the range |
| `child` | pointers, slices, optionals, arrays | the element type |
| `mutable` | pointers | whether it's `*mut` |
| `len` | arrays, tuples | |
| `fields` | structs, tuples | a list of `builtin.Field` |
| `variants` | unions | a list of `builtin.Variant` |
| `tag_type` | tagged unions | the tag's integer type |
| `decls` | every type | the declarations attached to it (methods, constants, nested types) |
| `params`, `return_type` | procedures | |

A `builtin.Field` has `name`, `value_type`, `index`, `has_default` and
`offset` (where it starts, in bytes, like C's `offsetof`); a
`Variant` has `name`, `value_type`, `index` and `tag`; a `Decl` has
`name`, `value_type` and `index`. These lists exist only at compile time:
they have a `len`, and an index known at compile time.

## Loops over fields

A `for` over one of these lists is **unrolled**: the body is compiled
once per item, with the item known at compile time in each copy. So
`f.get(value)` reads *that* field, with its own type, and
`if f.value_type == bool` keeps only the matching branch. `by` works here
too (`T.fields by -1` goes from the last field to the first):

```nox
std := import("std.nox");
using std.prelude;

Server := struct { host: *str, port: u16, verbose: bool = false, workers: u8 = 4 };

// Prints any struct as `key=value` lines, booleans as yes/no.
with T: type {
    require(T.is.struct());

    dump := proc(value: T) {
        for f: in T.fields {
            if f.value_type == bool {
                println(f"{f.name}={"yes"& if f.get(value) else "no"&}");
            } else {
                println(f"{f.name}={f.get(value)}");
            }
        }
    };
}

main := proc() {
    dump(Server{ .host = "localhost"&, .port = 8080 });
};
```

```output
host=localhost
port=8080
verbose=no
workers=4
```

There's no runtime type information involved: the compiled `dump` for
`Server` is four `println` calls.

## Writing fields: a configuration loader

`f.set(x mut&, v)` writes a field. With it, the reverse of `dump` is a
generic loader that fills any struct from `key=value` lines, parsing each
value according to its field's type:

```nox
std := import("std.nox");
using std.prelude;
using std.testing;

Server := struct { host: *str = "localhost"&, port: u16 = 80, verbose: bool = false, workers: u8 = 4 };

LoadError := union { unknown_key: *str, bad_value: *str, missing_equals:, parse: std.ParseIntError };

// Sets the fields named in `text`; the others keep their defaults.
// Strings point into `text`.
load := proc(T: type, text: *str) -> Result(LoadError, T) {
    require(T.is.struct());
    out: T = .{ };
    with lines := text.tokenize("\n"&) while lines mut&.next()? => line: {
        eq := line.index_of_scalar('=')? orelse return .missing_equals;
        key := line.part(0, eq).trim(" "&);
        value := line.part(eq + 1, line.len).trim(" "&);
        found := false;
        for f: in T.fields {
            if key.eq(f.name&) {
                found = true;
                if f.value_type == bool {
                    if value.eq("yes"&) {
                        f.set(out mut&, true);
                    } else if value.eq("no"&) {
                        f.set(out mut&, false);
                    } else {
                        return .{ .bad_value = key };
                    }
                } else if f.value_type.is.integer() {
                    f.set(out mut&, try f.value_type.parse(value));
                } else if f.value_type == *str {
                    f.set(out mut&, value);
                }
            }
        }
        if !found { return .{ .unknown_key = key } }
    }
    return out;
};

test_load := proc() -> Result(Error) {
    s := load(Server, "port = 8080\nverbose = yes\nhost = example.org"&).ok;
    try expect(s.port == 8080 and s.verbose and s.workers == 4 and s.host.eq("example.org"&));
    try expect(load(Server, "colour = red"&).err.unknown_key.eq("colour"&));
    try expect(load(Server, "port = 99999"&).err == .parse);     // doesn't fit in a u16
    return .ok;
};
```

Two details worth a second look. `load` takes the type as an ordinary
parameter, `T: type`, since no argument would let the compiler infer it
(and `require` works at the top of such a procedure too). And
`f.value_type.parse(value)` calls the `parse` of *that field's* type, so
`port` is parsed as a `u16` and `workers` as a `u8`, with their own
overflow checks; the unrolled loop makes each a direct call.

## Unions, by variant

`T.variants` works the same way for unions, and `u.tag_name()` gives the
active variant's name at run time (`T.from_tag_name(name)` goes the other
way, null for a name there isn't):

```nox
std := import("std.nox");
using std.prelude;
using std.testing;

Event := union { click: (i32, i32), key: u8, quit: };

// How many variants of `T` carry a payload.
payload_count := proc(T: type) -> usize {
    require(T.is.union());
    n: usize = 0;
    for v: in T.variants {
        if v.value_type != () { n += 1 }
    }
    return n;
};

test_variants := proc() -> Result(Error) {
    try expect(payload_count(Event) == 2);
    e: Event = .{ .key = 'q' };
    try expect(e.tag_name().eq("key"&));
    for v: in Event.variants {
        if v.name&.eq("key"&) { try expect(v.get(e) == 'q') }
    }
    return .ok;
};
```

## Reflection in the standard library

Much of the standard library is written this way, which is why it needs
so little from the compiler:

- f-strings print structs, unions, tuples, arrays and optionals by
  looping over their fields and variants (`lib/builtin/format.nox`);
- `x.hash()` hashes any value field by field (`std.hash`), so any struct
  can be a `HashMap` key;
- `std.json` reads and writes structs by their fields;
- `==` on structs compares field by field.

## Exercises

1. Make `dump` handle nested structs, by calling itself when
   `f.value_type.is.struct()`.
2. Make `load` accept `f64` fields (`f64.parse` exists) and reject
   duplicates (`port = 1` twice).
3. Write `field_names(T) -> *str` that returns `"a, b, c"`, computed at
   compile time. (Hint: f-strings with only compile-time values are
   strings; `a.cat(b)` concatenates them.)
