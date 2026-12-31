# 17. C and the machine

Nox calls procedures as C does and reads C's headers, so it sits next to
C naturally: calling a C library costs nothing more than a C call, and C
can call Nox. This chapter covers
the boundary, then the low-level features you need when the other side
isn't C but the hardware: exact layouts, alignment, `volatile`, and
assembly.

## Declaring C functions

`extern name: proc(...) -> R;` declares a C function, using Nox types
for its parameters. C's own types are in `import("c")`:

```nox
std := import("std.nox");
c := import("c");

extern abs: proc(x: c.int) -> c.int;
extern strlen: proc(s: c.str) -> c.size_t;
extern strchr: proc(s: c.str, ch: c.int) -> ?c.str;
extern printf: proc(format: [*]u8, ..) -> c.int;      // variadic: `..`

main := proc() {
    std.println(abs(-42));
    std.println(strlen("hello"));
    if strchr("hello", 'l')? => rest: {
        std.println(f"{rest}");           // the text before its 0: "llo"
    }
    std.io.flush();                       // println's buffer first: printf has its own
    _ = printf("%d %s\n\x00"&.ptr, c.int.from(7), "from printf\x00"&.ptr);
};
```

```output
42
5
llo
7 from printf
```

- C strings end with a zero byte; Nox strings don't. `c.str` is C's
  `const char *`, a pointer to bytes that end with a 0 (`Ended(u8, 0)`):
  a string literal converts to it, and is then stored with the 0.
  `s.len()` counts the bytes, `s.items()` is them as a `*[]u8`, and
  `?c.str` is a `char *` that may be NULL. Elsewhere (printf's arguments
  here), write the `\x00` yourself and pass the pointer, `"text\x00"&.ptr`.
- `c.int`, `c.long`, `c.size_t`, ... are distinct types with the size the
  C compiler gives them on the target. Conversions to them follow what C
  *guarantees*, so code that compiles here compiles everywhere: an `i16`
  converts to `c.int` (always at least 16 bits), but an `i32` needs
  `c.int.from(x)`, because `int` may be 16 bits somewhere.
- C's `printf` writes through C's own buffer, and Nox's `println` through
  Nox's: call `std.io.flush()` before mixing them, or the lines can come
  out of order.
- A variadic C function ends its parameters with `..`. Only numbers,
  bools and pointers can go there, as C expects.
- `extern "m" name: ...` also links the C library `m` (`-lm`).

## Importing a header

Declaring functions one by one gets old. `import("name.h")` runs the C
compiler's preprocessor on a header and translates it into a namespace:
functions, structs, unions, typedefs, enum constants and simple
`#define`s.

```nox
std := import("std.nox");
c := import("c");
stdlib := import("stdlib.h");
math := import("math.h");

// A comparison for C's qsort: a Nox procedure, called by C.
compare := proc(a: ?[*]u8, b: ?[*]u8) -> c.int {
    x := (*i32).from(a?)*;
    y := (*i32).from(b?)*;
    return -1 if x < y else 1 if x > y else 0;
};

main := proc() {
    xs := [5, 3, 9, 1];
    stdlib.qsort(c.void(xs mut&), xs.len, i32.size, compare&);
    std.println(xs);
    std.println(math.floor(math.M_PI * 100.0) / 100.0);
};
```

```output
[1, 3, 5, 9]
3.14
```

C's pointers become optional many-item pointers (`T *` is `?[*mut]T`,
`const T *` is `?[*]T`, `void *` is `?[*mut]u8`), since C pointers may be
null and may point at arrays. A function pointer becomes
`?*proc(...)`, so `compare&` passes a Nox procedure to C directly: Nox
procedures already use C's calling convention. What can't be translated
(a macro with statements, `va_list`) becomes a compile error *if you
use it*, explaining why. The [language reference](../reference/language.md) has the full table.

Your own C code works the same way: `import("shapes.h")` next to your
file, and the `.c` file on the command line, `nox run main.nox shapes.c`.

## Windows' and macOS's objects

Much of Windows and macOS isn't plain C functions but objects: COM and
WinRT on Windows, Objective-C on macOS. `std.com` and `std.objc` call their
methods by name, so you don't have to write a layer of C++ or Objective-C
in between.

Windows' C headers describe COM's interfaces completely, so a call is
checked while compiling, like any other. With a header of your own next
to the program,

```c
// devices.h
#define INITGUID           /* the ids have their values */
#define COBJMACROS
#include <windows.h>
#include <mmdeviceapi.h>
```

this counts what can play sound:

<!-- fragment -->
```nox
std := import("std.nox");
using std.prelude;
com := std.com;
win := import("devices.h");

main := proc() -> Result(Error) {
    try com.start();
    defer com.stop();
    devices := try com.create(win.IMMDeviceEnumerator, win.CLSID_MMDeviceEnumerator&, win.IID_IMMDeviceEnumerator&);
    defer com.release(devices);

    list: ?[*mut]win.IMMDeviceCollection = null;
    try com.call(devices, "EnumAudioEndpoints", (win.eRender, win.DEVICE_STATE_ACTIVE, list mut&));
    defer com.release(list);
    n: win.UINT = 0;
    try com.call(list, "GetCount", (n mut&,));
    println(f"{n} sound outputs");
    return .ok;
};
```

`com.call` checks the HRESULT that nearly every method answers, so a
failure is an error like any other; `com.get` gives the plain value.
COM counts who uses an object, and nothing here does it for you: what you
were given, you `release`.

On macOS, a message says what it gives back first, then the object, the
message's name and its arguments:

<!-- fragment -->
```nox
std := import("std.nox");
using std.prelude;
objc := std.objc;

main := proc() -> Result(Error) {
    try objc.load("AppKit");
    pool := objc.pool();
    defer pool.drop();

    board := objc.send(objc.Object, objc.class("NSPasteboard"), "generalPasteboard", ());
    _ = objc.send(isize, board, "clearContents", ());
    kind := objc.string("public.utf8-plain-text"&);
    copied := objc.send(bool, board, "setString:forType:", (objc.string("from Nox"&), kind));
    if copied { println("copied") }
    return .ok;
};
```

Nox doesn't read Objective-C's headers, so the types are yours to give, as
Apple's documentation writes them (`NSInteger` is an `isize`, `CGFloat` an
`f64`, `BOOL` a `bool`). In debug and safe builds every call asks the object
what the method really takes, and a wrong type stops the program with a
message that says both. Objects you didn't get from a method starting with
`alloc`, `new` or `copy` are lent until the pool is dropped; `objc.retain`
keeps one. `std.objc` also makes classes and blocks out of your own
procedures, for what calls you back: the [standard library
reference](../reference/stdlib.md) has the list.

## Exporting to C

`extern name := proc ...` at the top level defines a C function called
`name`, for C to call:

<!-- fragment -->
```nox
// mathlib.nox
c := import("c");

extern math_hypot := proc(a: f64, b: f64) -> f64 {
    return import("std.nox").math.sqrt(a * a + b * b);
};
```

```sh
nox build mathlib.nox --lib        a static library: libmathlib.a
nox build mathlib.nox --shared     a shared one: .so, .dll or .dylib
```

C then declares `double math_hypot(double, double);` and links the
library (a static one on Linux with `-lm -lpthread` after it). The exported
names must be C identifiers that don't start with `nox_` or `f_`; their
parameters can't be compile-time ones (a C caller has no compiler at hand).
Nothing else of the library can be seen from outside, so a program can have
several libraries written in Nox.

## Layout

Chapter 7 introduced the three struct layouts. At the C boundary they
matter:

| Nox | Layout | Use |
|---|---|---|
| `struct { }` | reordered by the compiler to save padding | everything internal |
| `struct.ordered { }` | C's: declaration order, C's padding | structs shared with C, file headers |
| `struct.packed { }` | bits, in declaration order, no padding | bit fields, wire formats, registers |
| `union.raw { }` | C's union: no tag, unchecked | unions shared with C |
| `struct.opaque` | none: no fields, no size, only pointers to it | handles (C's `DIR`, `FILE` on some systems) |

`align(N)` raises the alignment of a variable or field, and pointers
carry it: `x&` of an `align(64)` variable is a `*align(64) T`, which
converts to a plain `*T` but not back. `(*align(16) T).from(p)` checks the
alignment at run time.

`T.bitcast(x)` reinterprets the bits of one fixed-layout type as another
of the same size: an `f32` as a `u32`, a packed struct as an integer.
Byte order is part of what you read, so for file and network formats use
`T.read(bytes, .big)` and `x.write(bytes, .little)` instead, or the
`std.mem.BigEndian(T)` field type, which stores an integer as its bytes:

```nox
std := import("std.nox");
using std.prelude;
using std.testing;
mem := std.mem;

// The start of a PNG chunk: a big-endian length, then a 4-byte type.
ChunkHeader := struct.ordered {
    length: mem.BigEndian(u32),
    kind: [4]u8,
};

test_wire := proc() -> Result(Error) {
    bytes: [8]u8 = [0, 0, 0x01, 0x00, 'I', 'H', 'D', 'R'];
    h := ChunkHeader.bitcast(bytes);
    try expect(h.length.get() == 256 and h.kind == "IHDR");
    try expect(u32.read(bytes&[0..4], .big) == 256);      // the same, read directly
    try expect(ChunkHeader.size == 8 and ChunkHeader.align == 1);
    return .ok;
};
```

## `volatile`

The optimizer assumes memory only changes when the program writes it, and
merges, reorders or removes reads and writes accordingly. For
memory-mapped hardware, where a read has effects and a register changes
by itself, that's wrong. A `*volatile T` pointer makes every read and
write through it happen, in order:

<!-- fragment -->
```nox
UART_DATA := (*mut volatile u32).from(0x4000_1000);   // a device register

send := proc(byte: u8) {
    UART_DATA* = byte;           // really written, every time
};
```

`volatile` is about the compiler, not about threads: it doesn't make
accesses atomic. Use `std.atomic` for that (chapter 16).

## `noalias`

The opposite promise helps the optimizer. In

<!-- fragment -->
```nox
add_into := proc(noalias dst: *mut []u8, src: *[]u8) {
    for d: in dst, s: in src {
        d* = d* + s*;
    }
};
```

`noalias` says that no other argument points into `dst`'s memory during
the call, so the compiler can add many bytes at once without first
checking whether writing `dst` changes `src` (it's C's `restrict`). Debug
and safe builds check the promise at each call and panic when the
arguments overlap; fast builds trust it, as C does.

## Branch hints

When one way of a branch is rare, say so as the block's first statement:

<!-- fragment -->
```nox
if n == 0 {
    builtin.branch_hint(.cold);
    return report_empty();
}
```

The compiler then moves that code out of the hot path. `.likely`,
`.unlikely` and `.cold` work in `if`/`else` branches, `switch` prongs
and loop bodies; first in a procedure, `.cold` marks the whole procedure
as rarely called. Hints never change what the program does.

## SIMD vectors

`Vec(N, T)` is N numbers handled at once: one instruction adds four
`f32`s where the processor has SIMD registers (SSE, AVX, NEON), and a few
where it hasn't. N is 1 to 256 (a `Vec(3, f32)` takes the room of four,
as in Zig); T is an integer of 8 to 64 bits, `f32`, `f64` or `bool`.

<!-- fragment -->
```nox
dot := proc(a: *[]f32, b: *[]f32) -> f32 {
    acc := Vec(8, f32).splat(0.0);
    i: usize = 0;
    while i + 8 <= a.len {
        acc += Vec(8, f32).from(a[i..i + 8]) * Vec(8, f32).from(b[i..i + 8]);
        i += 8;
    }
    return acc.sum();       // the rest of a and b, past the last 8, is left out here
};
```

Operators work item by item, and a plain number (`v * 2.0`), a value of
the item type (`dir * fraction` with `fraction: f32`) or an array literal
stands for a vector of that type. Integer arithmetic is checked
item by item in debug and safe builds, as for single numbers. Comparisons
give masks, `Vec(N, bool)`, which take `and`, `or` and `!`, and reduce to
one `bool` with `.all()` and `.any()`; `.sum()`, `.min()` and `.max()`
reduce numbers. A mask also says how many items are true, `m.count()`, and
which is the first, `m.first()` (null if none is), and it chooses:
`(a < b).select(a, b)` has the smaller item of each two, and `(v > 0).pack(v)`
those of `v` above 0, moved to the front. `Vec(N, T).from` converts from an array, a slice of
exactly N items, or another vector of N items; `v.store(dst)` writes the
items into a slice of N; `([N]T).from(v)` gives an array. `v[i]` reads or
writes one item, and so do `v.x`, `v.y`, `v.z` and `v.w` for the first
four. `v.shuffle([2, 0, 1])` rearranges: a new vector of the items at
those indices, which are known at compile time.

<!-- fragment -->
```nox
cross := proc(a: Vec(3, f32), b: Vec(3, f32)) -> Vec(3, f32) {
    return a.shuffle([1, 2, 0]) * b.shuffle([2, 0, 1]) - a.shuffle([2, 0, 1]) * b.shuffle([1, 2, 0]);
};
```

## Assembly

Assembly comes in two forms. Global assembly is whole procedures: a `.s`
file on the command line (`nox build main.nox start.s`), or text added
from Nox with `builtin.assemble(...)` in a top-level statement. Its
procedures are declared with `extern` and called like C functions:

<!-- fragment -->
```nox
builtin := import("builtin");
builtin.assemble(builtin.read_file("fast_add.s"));
extern fast_add: proc(a: u64, b: u64) -> u64;
```

That suits code with an unusual shape: a program's entry point, an
interrupt handler, a routine that switches stacks. For an instruction or
two that Nox has no operator for, `builtin.assemble` inside a procedure
puts them right there, in the procedure's code, with the values you give
it in registers:

<!-- fragment -->
```nox
builtin := import("builtin");

// x86-64: a byte from an I/O port
in8 := proc.inline(port: u16) -> u8 {
    return builtin.assemble("inb %dx, %al", .{ .dx = port }, struct { al: u8 }).al;
};

// x86-64: the processor's time-stamp counter, in two halves
timestamp := proc() -> u64 {
    r := builtin.assemble("rdtsc", .{ }, struct { eax: u32, edx: u32 }, .{ .memory = false });
    return u64.from(r.edx) << 32 | u64.from(r.eax);
};
```

The second argument holds the inputs: a field named after a register puts
the value in it (`.dx = port`), and any other name is written `%[name]` in
the text, in a register the compiler picks. The third is a struct type
of the outputs, and the call gives one of them. The fourth names the
other registers the text changes; `.memory = false` says it reads and
writes no memory, so the compiler can keep values in registers around it.
Since `in8` is `.inline`, a caller gets the `inb` instruction itself, not a
call. Nothing checks what the text does, so `nox audit` lists every use,
and the language reference has the rules (`builtin.assemble`).

## Seeing the C

Nox can write any program as C, which is how it builds for the systems
it makes no machine code for. `nox c file.nox -o out.c` writes that C,
and `--backend c --keep-c` builds through it and keeps it next to the
result. It's readable: one C function per
procedure instance, structs as C structs, checks as visible `if`s. When
you wonder what a piece of Nox costs, read it.

## Exercises

1. Declare `getenv` with `extern` and print `HOME` (or `USERPROFILE` on
   Windows). Compare with `std.os.getenv`. Which handles a missing
   variable more safely, and why?
2. Use `import("time.h")` to print the current year with `time` and
   `localtime`. What does the translation give `struct tm`?
3. Write a struct for a BMP file header (`struct.ordered`, little-endian
   fields) and read the width and height of a `.bmp` file.
