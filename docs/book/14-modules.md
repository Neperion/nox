# 14. Modules

A program grows past one file sooner or later. Nox's module system is
small: a file is a module, `import` loads one, `export` says what it
shares, and `using` brings names into scope. As usual, the pieces are
ordinary values: a module is a value of type `namespace`, and `import`
is a procedure that the compiler runs.

## Two files

```nox
// geometry.nox
export { Point, distance, ORIGIN }

std := import("std.nox");

Point := struct { x: f64, y: f64 };
ORIGIN := Point{ 0.0, 0.0 };

distance := proc(a: Point, b: Point) -> f64 {
    return std.math.hypot(a.x - b.x, a.y - b.y);
};

// Not exported: private to this file.
square := proc(x: f64) -> f64 { return x * x };
```

<!-- fragment -->
```nox
// main.nox
std := import("std.nox");
geo := import("geometry.nox");

main := proc() {
    p := geo.Point{ 3.0, 4.0 };
    std.println(geo.distance(geo.ORIGIN, p));      // 5.0
};
```

`import("geometry.nox")` looks for the file next to the importing one,
then in `lib/` (which is how `import("std.nox")` finds the standard
library). The path is a compile-time string, so `import(NAME)` with a
constant `NAME` works too.

A file shares only the names in its `export { ... }` list; everything
else is private. Using a private name is an error that says so
(`'square' is not exported by module 'geometry'`). A file without an `export`
list can't be imported at all: there would be nothing to get from it.

Top-level code in an imported file runs when it's imported (at compile
time, chapter 11), and so do its own imports: a module's checks happen
in every program that loads it.

## Namespaces

A **namespace** groups declarations under a name, inside a file:

```nox
std := import("std.nox");
using std.prelude;
using std.testing;

Temperature := namespace {
    to_fahrenheit := proc(c: f64) -> f64 { return c * 9.0 / 5.0 + 32.0 };
    to_celsius := proc(f: f64) -> f64 { return (f - 32.0) * 5.0 / 9.0 };
    BOILING_C := 100.0;
};

Temperature.to_kelvin := proc(c: f64) -> f64 { return c + 273.15 };   // added later

test_namespace := proc() -> Result(Error) {
    try expect(Temperature.to_fahrenheit(Temperature.BOILING_C) == 212.0);
    try expect(Temperature.to_kelvin(0.0) == 273.15);
    return .ok;
};
```

An imported module is the same kind of value: `std.type == namespace`.
So a namespace can be stored in a constant, and a procedure can take one
as a compile-time parameter (`proc(m: namespace)`), which is a way to
write code generic over a whole set of procedures.

## `using`

`using x;` makes the members of a namespace, module or type visible
without the prefix, from there to the end of the block (or the file, at
the top level):

```nox
std := import("std.nox");
using std.prelude;
using std.testing;

hypotenuse := proc(a: f64, b: f64) -> f64 {
    using std.math;                          // sqrt, pi, floor, ... in this procedure
    return sqrt(a * a + b * b);
};

circle_area := proc(r: f64) -> f64 {
    with using std.math {                    // only in this block
        return pi * r * r;
    }
};

test_using := proc() -> Result(Error) {
    try expect(hypotenuse(3.0, 4.0) == 5.0 and circle_area(1.0) > 3.14);
    return .ok;
};
```

`using std.prelude;` at the top of a file is the most common `using`:
`std.prelude` is a namespace holding the everyday names of the standard
library. What a file gets through `using` is never re-exported: it stays
private to that file.

Use it with restraint. `std.math.sqrt` says where `sqrt` comes from;
`sqrt` alone makes the reader look it up. `using` pays off where a
namespace's names are used densely, like a formula, and in tests.

## Extending builtin types

Chapter 5 mentioned that a file can add methods to builtin types. The
rule that makes that safe: the addition is visible **only in that
file**, plus the files that ask for it.

```nox
std := import("std.nox");
using std.prelude;
using std.testing;

// This file's `u8` has `is_vowel`; other files' `u8` doesn't.
u8.is_vowel := proc(self: Self) -> bool {
    switch self {
        'a', 'e', 'i', 'o', 'u', 'A', 'E', 'I', 'O', 'U' do { return true }
        else { return false }
    }
};

count_vowels := proc(text: *str) -> usize {
    n: usize = 0;
    for c: in text {
        if c*.is_vowel() { n += 1 }
    }
    return n;
};

test_extension := proc() -> Result(Error) {
    try expect(count_vowels("Nox is small"&) == 3);
    return .ok;
};
```

Writing `u8.is_vowel := ...` creates this file's own `u8`, the builtin
one plus `is_vowel`. To share it, the file exports `u8` (`export { u8 }`),
and another file gets the extended type with
`u8 := import("text_utils.nox").u8;` or `using import("text_utils.nox");`.
Two libraries can then both add a method called `is_vowel` to `u8`
without colliding, because neither is visible unless asked for.

Declarations attached to types you defined yourself (`Point.norm := ...`)
are visible everywhere the type is.

## Methods arrive with their module

Importing a module loads it whole, and generic methods its `with` blocks
attach to types (like `x.hash()` in `std.hash`, or `i32.parse` in
`std.parse`) exist from then on, whether or not you name the module
again. That's why `"text"&.trim(...)` works anywhere the standard
library is imported.

## C headers are modules too

`import("stdio.h")` translates a C header into a namespace of `extern`
declarations, structs and constants. Chapter 17 covers it.

## Exercises

1. Split chapter 13's configuration loader into `config.nox` (exporting
   `load` and `LoadError`) and a `main.nox` that uses it.
2. Make `geometry.nox` export a namespace `shapes` holding `circle_area`
   and `square_area`. What does a caller write to use them?
3. In two files, add different `i32.describe` methods. Import both into a
   third file with `using`. What happens? Then import only one.
