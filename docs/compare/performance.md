# Zero cost and safety: Nox against C, C++, Rust and Zig

Nox promises what its neighbours promise: abstractions that cost nothing
at run time, and safety checks that cost something only where you ask for
them. This page checks the promise. It compares Nox with C, C++, Rust and
Zig on data layout, generated code and safety, says where Nox matches
them and where it falls short, and what each shortfall would take to fix.
What became of the fixes is in [How Nox got here](../reference/history.md#layout-and-code-zero-cost-settled-before-the-port).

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
  optimizer facts: an overflow check turns into
  `__builtin_unreachable()`, so the C compiler may assume the arithmetic
  doesn't overflow (Zig's `ReleaseFast` semantics). Exhaustive `switch`es
  end with `__builtin_unreachable()` too.
- **Zero-size types** take no space: an empty struct, `[0]T`, a `()`
  field (`HashMap(K, ())` stores no values).

## Where it falls short

### 1. Niches: optionals and unions waste bytes

A *niche* is a bit pattern a type never uses. Rust stores an `Option`'s
`None`, or a whole enum's tag, in the niche of its payload, so the
optional costs nothing. **Done**: Nox does this too now (the rules are
in the reference, under Layout). Sizes on x86_64:

| Type | Nox before | Nox now | Rust | Zig | Why it can be smaller |
|---|---|---|---|---|---|
| `?*[]u8` | 24 | 24 | 16 | 16 | Rust's slice pointer is never 0; C's empty slices may be |
| `?bool` | 2 | 1 | 1 | 2 | a `bool` only uses 0 and 1 |
| `??bool` | 3 | 1 | 1 | 3 | 2 and 3 are free too |
| `??*u8` | 16 | 16 | 16 | 16 | (one niche value only; Rust doesn't do it either) |
| `union { n:, e:, s:, w: }` | 4 | 1 | 1 | 1 | the tag needs 2 bits (see 2) |
| `?` of that union | 8 | 1 | 1 | 2 | tag values 4 to 255 are free |
| `union { a: u64, b: u32, c: }` | 16 | 16 | 16 | 16 | |
| `Result(union { oom:, bad: }, struct { n: u32, on: bool })` | 12 | 8 | 8 | 12 | the error goes in the struct's spare bytes |
| `?` of that union | 24 | 16 | 16 | 24 | the tag's free values |
| `?struct { p: *u8, n: u32 }` | 24 | 16 | 16 | 24 | the field `p` is never 0 |
| `Result(union { oom:, bad: })` | 8 | 1 | 1 | 2 | |

Rust's rules, adapted:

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

This is a change of layout, not of meaning: no program changes behaviour
except one that reinterprets an optional's bytes (`T.bitcast` on a plain
union or optional, which `bitcast` already refuses for types without a
fixed layout).

### 2. Union tags are 4 bytes

A union's tag is a `u32` unless `union.tag(T)` says otherwise. Zig and
Rust use the smallest integer that holds the variants: one byte below 257
variants. **Done:** the smallest unsigned type, `u8` in practice. Combined
with niches, `Result(E)` with a payload-less `E` is one byte.

### 3. Constant data is built at run time (fixed)

Constants that live in memory (procedure tables like `Allocator`'s,
`Writer`'s and `Stream`'s, a constant struct whose address is taken,
zero-filled static buffers) are emitted as mutable C globals and filled
in by an initialization function when the program starts. The 4 KiB
buffer of stdout is written as 4,096 zeros in that function. Three costs:

- **No devirtualization.** A call through `a.vtable*.alloc*` loads a
  function pointer from writable memory, so the C compiler can't replace
  it with a direct call even when `a` is known to be the arena allocator.
  Zig's vtables are comptime-known constants in read-only memory, and
  LLVM devirtualizes such calls.
- **Start-up time and code size**: every constant is copied at start-up.
- **Safety**: tables of function pointers in writable memory are a
  classic target for memory-corruption exploits.

**Fix:** emit compile-time-known values as C static initializers, with
`const` when nothing can write them (constants, vtables), so they go to
`.rodata`, and leave zero-filled statics to `.bss`. **Done:** every global
whose value is a C constant (constants, vtables, `static` values built
from constants, `[0].repeat(N)`) is initialized by C, constants as
`static const`; trailing zeros of array initializers are left out, so the
stdout buffer is `{{ 0 }}` and lands in `.bss`. Later there was no
start-up function left at all: no code runs before `main`, so a global's
value must be known while compiling (a procedure run then may put the
address of a `static` in it, as std's stdout writer does). Reads and addresses go through a
non-`const` pointer (`(*(T*)&k_name)`), so the C code using them is
unchanged.

### 4. Large values are copied into every call (fixed)

Parameters are mutable copies, so passing a 4 KiB struct copies 4 KiB,
at every call. Rust passes large arguments by pointer in its ABI (a move
needs no copy), and Zig's parameters are immutable, so its compiler may
pass them by reference. C and C++ copy, like Nox.

Two ways out, to decide:

- **Read-only parameters** (Zig): the compiler then passes large ones by
  pointer. A breaking change (`x += 1` on a parameter stops compiling;
  write `y := x;`), and it inherits Zig's known pitfall: a parameter
  passed by reference changes if the caller writes the original through
  another pointer during the call.
- **Pass by pointer when it can't be observed**: for parameters the
  procedure never writes and never takes the address of, when no other
  argument is a `*mut` that could point to the same memory. Invisible to
  programs, conservative, and safe.

Suggested: the second; it needs no language change. **Done:** a
parameter over 16 bytes that the procedure never assigns (nor any part of
it) and never takes a mutable address of is passed by pointer. The caller
passes the address of its own local when the caller never takes that
local's address (so nothing can write it during the call), else the
address of a copy, so a parameter still behaves as a copy in every case.
A procedure used as a value (`f&`) goes through a thunk that takes the
value, so procedure pointers keep their C signature.

### 5. No `noalias` (fixed)

Two `*mut []u8` parameters may point to overlapping memory, so the C
compiler must assume that writing one may change the other, which blocks
vectorizing loops like `for d: in dst, s: in src { d* = s* }`. Rust tells
LLVM that `&mut` never aliases; Zig has a `noalias` parameter
qualifier; C has `restrict`.

**Fix:** a `noalias` modifier on pointer parameters, emitted as
`restrict`, with an overlap check at the call in `debug` and `safe`
builds (a panic instead of silent corruption, which neither C nor Zig
gives).

**Done:** `proc(noalias dst: *mut []u8, src: *[]u8)`. Pointer parameters
become `T *restrict`; a slice parameter becomes its slice struct with a
`restrict` pointer, which GCC honors: on a copy loop adding with
`u8.wrapping.add`, `-O fast` drops the run-time overlap test and its
scalar fallback (108 to 85 lines of assembly, both vectorized). Checked
builds compare the arguments' memory at the call; procedure pointers keep
their type. A plain `+` used not to vectorize at all in `fast` builds:
the overflow check, turned into `__builtin_unreachable()`, stopped GCC's
vectorizer. Unchecked `+`, `-` and `*` are now the plain C operations
(overflow is still undefined behavior in Nox; underneath it wraps), and
the same loop with `d* = d* + s*` is vectorized.

### 6. `unreachable` and `assert` don't inform the optimizer (fixed)

`std.unreachable()` and `std.assert(c)` are library procedures that
panic. In `fast` and `small` they still panic, so the optimizer learns
nothing from them. In Zig, `unreachable` and `assert` become assumptions
in `ReleaseFast` (`__builtin_unreachable()`), so `assert(i < len)` can
remove a later check. **Fix:** a builtin (`builtin.unreachable()`) that is
a panic in checked builds and an assumption otherwise; `std.unreachable`
and `std.assert` built on it.

**Done:** `builtin.unreachable()` follows the runtime safety setting
(`set_runtime_safety` included): `nox_panic` where checks are on,
`__builtin_unreachable()` where they are off. `std.assert` and
`std.unreachable` use it in `fast` and `small` builds and keep their
messages, with the caller's location, in `debug` and `safe`; at compile
time they still report.

### 7. Type-based aliasing (fixed)

The C compiler was free to assume that a `*u32` and a `*f32` never point
to the same memory (C's "strict aliasing"), but Nox lets a program convert
one pointer into the other (`(*u32).from(f&)`), so optimized builds could
miscompile it. Neither Rust nor Zig has type-based aliasing. Fixed:
`-fno-strict-aliasing` is now among the C flags.

### 8. SIMD

Zig has `@Vector`, Rust `std::simd` and intrinsics, C and C++ intrinsics
and compiler vector extensions. Nox had none; the C compiler's
auto-vectorization was all it got. Fixed: `Vec(N, T)`, emitted as
GCC/Clang vector extensions. Integer arithmetic stays checked item by
item in debug and safe builds; `fast` gives the plain vector operation.
`v.shuffle([2, 0, 1])` reorders the items of one vector; choosing between
two by a mask (Zig's `@select`) is still missing.

### 9. Smaller items

- **`std.Error` is 12 bytes** (fixed: it was 24, and 32 before niches),
  so `Result(Error, u32)` is 12 too and comes back in two registers on
  x86-64 and ARM64 (Zig's error codes are 2 bytes, Rust's `io::Error` 8,
  with anything more on the heap). It holds no text: no `.message`, no
  `*str` payloads (positions are `u32`), and `e.describe()` gives the
  words. Hot paths and libraries can still return smaller precise error
  unions (`mem.AllocError` is 1 byte).
- **Branch hints** (fixed): `builtin.branch_hint(.cold)` (or `.likely`,
  `.unlikely`) as the first statement of a branch, prong, loop body or
  procedure, as Zig's `@branchHint`: a cold or hot label in C (GCC moves
  the cold path out of line), or a cold or hot procedure. Panics were
  already cold (the panic procedure never returns).
- **`noinline`** (fixed): `proc.noinline(...)`, C's `noinline`.
- **Float formatting** (fixed): `{x}` on an `f32` or `f64` uses Ryu, as
  Rust and Zig do (`lib/builtin/ryu.nox`, 128-bit arithmetic, tables
  generated by `tools/gen_ryu.nox`), instead of calling `snprintf` and
  `strtod` until the text reads back: about 18 times faster, and truly
  shortest (`5e-324`, not `4.94065645841247e-324`). Explicit precisions
  (`{x#.3}`, `#e`, `#f`) and `f16`, `f80`, `f128` are written in Nox too:
  nothing calls `snprintf`.
- **Fibers** take 256 KiB of address space each, where a Rust future
  takes what its state needs (see [the post on function colours](https://neperion.github.io/noxlang/blog/counterpoint/function-colors.html)).

### 10. Allocation speed (measured)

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

These gaps are now closed (they were cheap):

- **Alignment checks** on every pointer conversion: `(*u32).from(p)`
  with a misaligned `p` panics in checked builds (`incorrect alignment`),
  as Zig's `@alignCast` does, not only for `*align(N) T` targets.
- **`DebugAllocator` poisons memory** with `0xAA` in `debug` and `safe`
  builds: freed memory, and new memory until it's written, so a read
  through a stale pointer shows recognizable garbage. It keeps freed
  blocks out of reuse for a while and panics when one was written.
- **Sanitizers for free**: `--sanitize` passes
  `-fsanitize=address,undefined` to the C compiler (`--sanitize=thread`
  for data races). Nothing else in the comparison gets AddressSanitizer
  this cheaply. The test suite runs clean under it.

What Nox doesn't attempt, on purpose: proving the absence of
use-after-free and data races, which is what Rust's borrow checker and
`Send`/`Sync` do. Its position is Zig's plus what can be known for sure
within a procedure ([book, chapter 9](../book/09-memory.md)).

## Summary

On generated code, Nox follows Zig, with the whole program compiled
together, so small procedures inline across modules. Constant tables are
read-only data, so calls through them can be devirtualized, and
`noalias` parameters give the optimizer what Zig's give LLVM. On data layout, union tags and niches now
follow Zig's and Rust's rules (settled before the compiler is rewritten,
since the second compiler must reproduce them). On safety it matches Zig, adds compile-time checks
neither Zig nor C++ have, and with `--sanitize` gets AddressSanitizer
and UBSan from the C compiler.
