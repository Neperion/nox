# Zero cost and safety: Nox against C, C++, Rust and Zig

Nox promises what its neighbours promise: abstractions that cost nothing at
run time, and safety checks that cost something only where you ask for them.
This page checks the promise. It compares Nox with C, C++, Rust and Zig on
data layout, generated code and safety, and says where Nox matches them and
where it falls short. How it came to be this way is in [How Nox got
here](../reference/history.md#layout-and-code-zero-cost-settled-before-the-port).

**How it was measured** (December 2026): a probe program printed the
sizes below; the C that `nox` generates in `-O fast` and `-O safe`
(`--backend c`) was read for representative procedures. Where this page
speaks of the C compiler, it is about that way of building; on x86-64,
AArch64 and WebAssembly, Nox's own optimizer does the work by default.
The other languages' numbers are their documented layout rules on a
64-bit target.

## Where Nox already pays nothing

- **Generics** are monomorphized: one copy per type, direct calls, as in
  C++ templates, Rust generics and Zig `comptime`.
- **Procedure values** (`proc` parameters) are compile-time values: the
  receiving procedure is specialized for each one, so the call is direct
  and inlinable, like a C++ lambda or a Rust closure passed by generic
  (and unlike a C function pointer).
- **The whole program is compiled together**, so small procedures inline
  across modules; C and C++ need LTO for that. Through C, it is several
  C files, compiled side by side (see the tooling reference): each file gets its
  own copy of the small procedures it calls, and of a larger one only it
  calls in a loop, so they still inline; the others inline only within
  their file. Nine small tests of the library (JSON, sorting, hash maps,
  formatting...) run as fast as from one C file, within 2% in all, and
  the compiler is 2.5% slower. `NOX_C_UNITS=1` makes one C file, which
  the C compiler sees whole.
- **`?*T` and `?[*]T`** are one pointer, `null` stored as 0 (Rust's and
  Zig's rule for pointers).
- **Struct fields are reordered** to save padding (largest alignment
  first), as Rust does; `struct.ordered` keeps C's order when it matters.
- **Slices** are a pointer and a length; **strings** are slices (no
  terminating zero to maintain, no hidden allocation).
- **F-strings** allocate nothing: a `Format` is two words, formatted
  straight into its destination.
- **Errors** are values (`Result`), propagated with a branch: no
  unwinding tables, no exceptions.
- **`for x: in slice`** has no bounds check at all; a checked `xs[i]` in
  `for i: in 0..xs.len` is a check the optimizer can prove away. In a
  loop that counts, checks that depend only on the counter are made once,
  before the loop.
- **Runtime safety checks disappear in `fast` and `small`**, and become
  optimizer facts: a bounds check turns into
  `__builtin_unreachable()`, so the C compiler may assume the index is in
  range (Zig's `ReleaseFast` semantics). Arithmetic becomes C's plain
  operation. Exhaustive `switch`es
  end with `__builtin_unreachable()` too.
- **Zero-size types** take no space: an empty struct, `[0]T`, a `()`
  field (`HashMap(K, ())` stores no values).

## Point by point

### Optionals and unions use spare bit patterns

A *niche* is a bit pattern a type never uses. Nox stores an optional's
`null`, or a union's tag, in the niche of its payload, as Rust does, so
the optional often costs nothing (the rules are in the
[reference](../reference/language.md#layout)). Sizes in bytes on x86-64:

| Type | Nox | Rust | Zig | What makes it small |
|---|---|---|---|---|
| `?*[]u8` | 16 | 16 | 16 | a slice's pointer is never 0 |
| `?bool` | 1 | 1 | 2 | a `bool` only uses 0 and 1 |
| `??bool` | 1 | 1 | 3 | 2 and 3 are free too |
| `??*u8` | 16 | 16 | 16 | nothing: a pointer has one spare value, 0 |
| `union { n:, e:, s:, w: }` | 1 | 1 | 1 | the tag needs 2 bits |
| `?` of that union | 1 | 1 | 2 | tag values 4 to 255 are free |
| `union { a: u64, b: u32, c: }` | 16 | 16 | 16 | nothing: a `u64` uses every value |
| `?` of that union | 16 | 16 | 24 | the tag's free values |
| `Result(union { oom:, bad: }, struct { n: u32, on: bool })` | 8 | 8 | 12 | the error goes in the struct's spare bytes |
| `?struct { p: *u8, n: u32 }` | 16 | 16 | 24 | the field `p` is never 0 |
| `Result(union { oom:, bad: })` | 1 | 1 | 2 | the tag's free values |

The rules are Rust's, adapted:

- **Niches of a type**: the value 0 of every pointer kind (`*T`, `[*]T`,
  `*proc`, a slice's pointer: never null, even when empty, as in Rust and
  Zig); 2 to 255 of `bool`; the values of a
  union's tag that no variant uses; the high bits of an odd-width integer
  stored in a wider one (a `u3` in a byte leaves 248 values free); and,
  for a struct or a tuple, the niches of any one of its fields.
- **Using them**: `?T` stores `null` in a niche of `T` when there is
  one; a union stores its tag in the niche of its largest payload when
  the other payloads fit beside the niche (that covers `Result(E)` with a
  payload-less `E`, `union { some: T, none: }`, `Result(E, S)` for a
  struct `S` with a spare byte, and nested optionals while values
  remain). Like Rust, `Result(E, bool)` stays 2 bytes: packing `E`'s
  values into the `bool`'s niche would leave the error without an
  address of its own.
- **Not** for layouts that C or the program fixes: `struct.packed`,
  `union.raw`, `union.tag(T)` keep their declared layout, so C interop
  and file formats are unaffected (a `struct.ordered` keeps its layout
  too; a `?` of it may use a field's niche).

### Union tags are one byte

A union's tag is the smallest unsigned integer that holds its variants,
as in Zig and Rust: `u8` up to 256 variants, unless `union.tag(T)` says
otherwise. Together with niches, that makes a `Result(E)` with a
payload-less `E` one byte.

### Constants are data, not start-up code

Constants that live in memory (procedure tables like `Allocator`'s,
`Writer`'s and `Stream`'s, a constant struct whose address is taken) are
part of the executable, in read-only memory, and zero-filled statics take
no room in it. No code runs before `main`, so there is no start-up cost,
and a table of procedure pointers isn't something a memory bug can
overwrite. A call through a table the compiler can see whole may become a
direct call, as with Zig's vtables.

### Large parameters go by pointer when nobody can tell

Parameters are copies that the procedure may change, as in C and C++,
where a 4 KiB struct is copied at every call. Rust passes large arguments
by pointer (a move needs no copy), and Zig's parameters are immutable, so
its compiler may pass them by reference, with a known pitfall: the
parameter changes if the caller's original is written during the call.

Nox passes a parameter over 16 bytes by pointer when the procedure never
assigns it (nor any part of it) and never takes a mutable address of it.
The caller gives the address of its own local when nothing can write that
local during the call, else the address of a copy, so a parameter behaves
as a copy in every case. A procedure used as a value (`f&`) goes through a
small one that takes the value, so procedure pointers keep their C
signature.

### `noalias`

Two `*mut []u8` parameters may point to overlapping memory, so a compiler
must assume that writing one may change the other. Rust tells LLVM that
`&mut` never aliases; Zig has `noalias` and C has `restrict`. So does Nox:
`proc(noalias dst: *mut []u8, src: *[]u8)`. In `debug` and `safe` builds
the arguments' memory is compared at the call, and an overlap is a panic
instead of silent corruption, which neither C nor Zig gives. Through C, it
is `restrict`: on a copy loop that adds with `u8.wrapping.add`, GCC drops
its run-time overlap test and the scalar loop behind it.

### `unreachable` and `assert` inform the optimizer

`builtin.unreachable()`, and `std.unreachable` and `std.assert`, which are
built on it, are panics where checks are on and assumptions where they are
off, as in Zig's `ReleaseFast`. So `assert(i < len)` can remove a later
check. `builtin.unreachable()` follows `set_runtime_safety` too, and at
compile time all three report.

### No type-based aliasing

C lets its compiler assume that a `*u32` and a `*f32` never point to the
same memory. Nox lets a program convert one pointer into the other
(`(*u32).from(f&)`), so it makes no such assumption, as Rust and Zig make
none, and builds its C with `-fno-strict-aliasing`.

### SIMD

Zig has `@Vector`, Rust `std::simd` and intrinsics, C and C++ intrinsics
and compiler vector extensions. Nox has `Vec(N, T)`. Integer arithmetic on
it is checked item by item in `debug` and `safe` builds; `fast` gives the
plain vector operation.

### Errors, floats and hints

- **`std.Error` is 12 bytes**, and so is a `Result(Error, u32)`, which
  comes back in two registers on x86-64 and ARM64. It holds no text:
  positions are `u32`, and `e.describe()` gives the words. Zig's error
  codes are 2 bytes and hold nothing else; Rust's `io::Error` is 8, with
  anything more on the heap. Smaller, precise error unions are there for
  hot paths (`mem.AllocError` is 1 byte).
- **Floats** print with Ryu, as in Rust and Zig: the shortest text that
  reads back exactly (`5e-324`). Precisions (`{x#.3}`, `#e`, `#f`) and
  `f16`, `f80` and `f128` are written in Nox too: nothing calls
  `snprintf`.
- **Branch hints** are `builtin.branch_hint(.cold)` (or `.likely`,
  `.unlikely`), as Zig's `@branchHint`, and `proc.noinline(...)` is C's
  `noinline`. Panics are cold without a hint.

### Allocation speed

Twenty million allocations of a 24-byte struct through the
`Allocator` interface, on a Linux container with GCC and glibc:

| allocator | `fast` | `safe` |
| --- | --- | --- |
| `ArenaAllocator`, reset after every 100,000 | 0.034 s | 0.06 s |
| `allocator`, each freed right away | 0.09 s | 0.095 s |
| `allocator`, freed in rounds of 100,000 | 0.17 s | 0.20 s |
| `c_allocator` (`malloc`), each freed right away | 0.15 s | 0.155 s |
| `c_allocator` (`malloc`), freed in rounds of 100,000 | 0.19 s | 0.22 s |

The arena is under 2 ns an allocation. `std.heap.allocator`, std's own
heap, takes about 4.5 ns for an allocation and its free when the block
goes back at once (the thread's cache hands the same block out again),
against 7.5 ns for `malloc`, and stays a little ahead when blocks are
freed in rounds. With 8 threads allocating and freeing at once, both
take the same time and memory. `ArenaAllocator.reset(.retain_capacity)`
keeps its largest chunk, so a compiler that allocates per file from one
arena reuses the same memory for every file without asking the heap
again. An arena that is never reset touches new pages all the time: the
same 20 million allocations without a reset take 0.17 to 0.22 s, mostly
the kernel handing out 480 MB of fresh pages.

## Where it falls short

- **The optimizer is young.** Nox's own machine code is behind GCC's and
  LLVM's in some loops: a third behind C in [Counting
  words](https://neperion.github.io/noxlang/blog/side-by-side/counting-words.html).
- **Fibers** take 256 KiB of address space each by default, where a Rust
  future takes what its state needs (see [the post on function
  colours](https://neperion.github.io/noxlang/blog/counterpoint/function-colors.html)).
- **Choosing between two vectors by a mask** (Zig's `@select`) is missing;
  `v.shuffle([2, 0, 1])` reorders the items of one.

## Safety

| | C | C++ | Rust | Zig | Nox |
|---|---|---|---|---|---|
| Out-of-bounds index | no | opt-in (`at`) | always checked | checked in safe modes | checked in `debug`/`safe` |
| Integer overflow | UB (signed) | UB (signed) | checked in debug, wraps in release | checked in safe modes | checked in `debug`/`safe` |
| Null pointer | no | no | no null references | `?*T` | `?*T` |
| Wrong union variant read | no | `std::variant` throws | impossible (`match`) | checked in safe modes | checked in `debug`/`safe` |
| Uninitialized read | no | no | compile error | `0xAA` only | compile error within a procedure, `0xAA` beyond |
| Use after free | no | no | compile error | `DebugAllocator` | compile error when certain, mostly within a procedure; `0xAA` in freed memory in `debug`/`safe`; `DebugAllocator` catches double frees and late writes |
| Returning a local's address | warning | warning | compile error | partly | compile error (certain cases) |
| Misaligned pointer conversion | UB | UB | `unsafe` | checked (`@alignCast`) | checked (`T.from`) |
| Data races | no | no | compile error (`Send`/`Sync`) | no | no |

Three of these cost little:

- **Alignment checks** on every pointer conversion: `(*u32).from(p)`
  with a misaligned `p` panics in checked builds (`incorrect alignment`),
  as Zig's `@alignCast` does.
- **`DebugAllocator` poisons memory** with `0xAA` in `debug` and `safe`
  builds: freed memory, and new memory until it's written, so a read
  through a stale pointer shows recognizable garbage. It keeps freed
  blocks out of reuse for a while and panics when one was written.
- **C's sanitizers**: `--sanitize` passes `-fsanitize=address,undefined` to
  the C compiler (`--sanitize=thread` for data races). C and C++ get them
  with the same flags. The test suite runs clean under it.

What Nox doesn't attempt, on purpose: proving the absence of
use-after-free and data races, which is what Rust's borrow checker and
`Send`/`Sync` do. Its position is Zig's plus what can be known for sure
within a procedure ([book, chapter 9](../book/09-memory.md)).

## Summary

On generated code, Nox follows Zig, with the whole program compiled
together, so small procedures inline across modules. Constant tables are
read-only data, so calls through them can be devirtualized, and `noalias`
parameters give the optimizer what Zig's give LLVM. On data layout, union
tags and niches follow Rust's rules. On safety it matches Zig, adds
compile-time checks neither Zig nor C++ have, and with `--sanitize` gets
AddressSanitizer and UBSan from the C compiler.
