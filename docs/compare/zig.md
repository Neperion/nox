# Nox and Zig

Nox borrows a lot from Zig. This document walks through the
[Zig 0.17.1 language reference](https://ziglang.org/documentation/0.17.1/)
in its own order and says, for each feature, where Nox stands:

| Mark | Meaning |
|---|---|
| = | the same in Nox (perhaps with other spelling) |
| ≈ | the need is covered differently |
| + | Nox has something Zig doesn't |
| − | Zig only, and not wanted in Nox |
| … | not in Nox yet |
| ? | undecided |

The [tour](../learn/tour.md) shows Nox by example and the [language reference](../reference/language.md) has
its exact rules; the [design decisions](decisions.md) list the reasons behind the differences.

## Comments, identifiers, values

| Zig | Nox | |
|---|---|---|
| `//` comments, no block comments | the same | = |
| `///` doc comments, `//!` top-level doc comments | none: a comment is a comment | − |
| identifiers, `@"any text"` identifiers | the same | = |
| labels `blk:` | `@blk`, and string labels `@@"Some label"` | + |
| `u0`..`u65535`, `i1`..`i65535`, `isize`, `usize` | `i1`..`u128` (odd widths stored in the next C type), `isize`, `usize` | ≈ |
| `c_int`, `c_long`, ... | `import("c")`: `c.int`, `c.long`, ..., distinct types with the C size on the target; implicit conversions use only what C guarantees on every target (`i16` → `c.int` yes, `i32` → `c.int` needs `.from`) | ≈ |
| `f16` `f32` `f64` `f80` `f128`, `bool`, `type` | the same | = |
| `noreturn` | `builtin.Never`, defined in Nox as `union { }`: a union without variants has no values, and converts to any type | ≈ |
| `comptime_int`, `comptime_float` | `int`, `compl f128` (exact while folded, `f128` precision) | = |
| `anyopaque`, `anyerror` | no equivalent (errors are ordinary unions, see Errors) | − |
| | `str` (text: bytes that are valid UTF-8), `namespace` | + |
| `true`, `false`, `null` | the same | = |
| `undefined` (and `self.* = undefined` in `deinit`) | `undefined` too, `x: T;` for short; reading an undefined local, also after a call whose body does `p* = undefined;` to it (every `drop`), is a compile error, and the bytes are 0xAA in debug and safe builds | + |

### Strings

| Zig | Nox | |
|---|---|---|
| a literal is a pointer to a null-terminated array, `*const [N:0]u8` | a literal is a `str` value (compile time only); `"hi"&` is a `*str`, and it converts to `[N]u8` | ≈ |
| sentinel (`0`) after every literal | no promise of a terminator, except for a literal converted to `c.str` (`Ended(u8, 0)`, stored with its 0); a `[*]u8` for C is `"hi\x00"&.ptr` | ≈ |
| code point literals `'💯'` are `comptime_int`, code points `u21` | a type for them, `char`, that is never an invalid one; a literal is a `char`, or a number where one is wanted | + |
| escapes `\n \r \t \\ \' \" \xNN \u{N}` | the same, plus `\0` and `\{ \}` (for f-strings) | = |
| multiline strings, lines starting with `\\` | none | − |
| | raw strings `` `C:\path` `` (no escapes) | + |
| | f-strings `f"x = {x#x}"` (Zig formats with `std.fmt` and a format string) | + |

### Assignment and destructuring

| Zig | Nox | |
|---|---|---|
| `const` / `var` | top-level declarations are constant, locals are variables; locals holding types, procedures, namespaces or `int`s are constants | ≈ |
| immutable locals (`const x = f();`) | none: every runtime local is mutable | − |
| a variable must be initialized (or set to `undefined`) | `x: T;` allowed, with a definite-initialization check | ≈ |
| destructuring tuples, arrays and vectors | tuples, arrays and structs: `(a:, b:) = pair;` declares, `(a, b) = pair;` assigns | + |

## Tests

| Zig | Nox | |
|---|---|---|
| `test "name" { }` blocks, left out of normal builds | top-level procedures named `test...`, run by `nox test` | ≈ |
| a test fails by returning an error | the same (`Result(E)`), or by panicking | = |
| doctests: `test decl_name { }` documents a declaration | none | … |
| `--test-filter`, `error.SkipZigTest` | `nox test --filter`, `return std.testing.skip("why"&)` | = |
| `std.testing.allocator` reports leaks | the same | = |
| `@import("builtin").is_test` | `std.testing.is_test` (`builtin.is_test()`) | = |

## Variables

| Zig | Nox | |
|---|---|---|
| container-level `const` | top-level declarations, known at compile time | = |
| container-level `var` | `static` | = |
| a `var` in a struct declared inside a function, to keep a value across calls | `static` inside the procedure | + |
| `threadlocal var` | `static.thread x: T = v;` (C's `_Thread_local`), also inside procedures | = |
| `comptime var` | none: a compile-time value is always a constant in runtime code; procedures run by the compiler have ordinary mutable locals | − |

## Integers and floats

| Zig | Nox | |
|---|---|---|
| literals: decimal, `0x`, `0o`, `0b`, `_` separators, no size limit | the same | = |
| overflow is illegal behavior, checked in Debug and ReleaseSafe | the same (`-O debug`, `-O safe`), and a compile error at compile time | = |
| wrapping `+%` and saturating `+|` operators | namespaces, `i32.wrapping.add(a, b)`, `i32.saturating.add(a, b)`, usually brought in with `using i32.wrapping;`: no operators | ≈ |
| `comptime_float` has `f128` precision | the same; a constant too large for its type is an error | = |
| a float literal coerces to an integer type when it has no fraction | the same | = |
| hex float literals | the same | = |
| no literal for NaN and infinity: `std.math.inf(f64)` | `f64.inf`, `f64.nan` | + |
| `@setFloatMode(.optimized)` | none | … |

## Operators

| Zig | Nox | |
|---|---|---|
| `+ - * / % << >> & \| ^ ~`, comparisons, `and or !` | the same | = |
| wrapping `+% -% *%`, saturating `+\| -\| *\| <<\|` | procedures instead: `T.wrapping.add/sub/mul/neg`, `T.saturating.add/sub/mul/shl`; `using T.wrapping;` or `with using T.wrapping { }` for unqualified names | ≈ |
| `a ++ b` (arrays, at compile time) | `a.cat(b)` | ≈ |
| `x.*`, `&x` | `x*`, `x&` (postfix); `x mut&` for a writable pointer, `x&` is read-only | ≈ |
| `x.?` | `x?` | = (`x.?.n = 7` and `&x.?` too: `x?.n = 7`, `x? mut&`) |
| `a orelse b` | `a? orelse b`: `orelse` falls back whenever its left side can't give a value, so it also works on `r.ok`, `array[i]` (bounds) and `u.variant` | + |
| `a catch b`, `a catch \|err\| b` | `r.ok orelse b` (a Result is a union) | ≈ |
| `try a` (prefix) | the same | = |
| `a \|\| b` merges error sets | none: errors are unions, composed by nesting | − |
| `if (c) a else b` as an expression | `a if c else b` | ≈ |
| precedence: `orelse`/`catch` with `& ^ \|` | `orelse` with `\|`; `&` and `^` bind tighter, as in C | ≈ |
| spacing never matters | the same: `*` and `&` after an operand are decided by the next token, and for `x*(...)` / `x*-y` by the type of `x` | = |

## Arrays, vectors, pointers, slices

| Zig | Nox | |
|---|---|---|
| `[N]T`, `[_]T{ ... }` | `[N]T`, `[.]T = [ ... ]` | = |
| multidimensional `[4][5]f32` | the same | = |
| `@splat(x)` | `[x].repeat(n)` | ≈ |
| sentinel-terminated arrays `[N:0]T` | none | … |
| `@Vector(N, T)` (SIMD) | `Vec(N, T)`: operators item by item, masks, `splat`, `from`/`store`, `.sum()`/`.all()`... | ≈ |
| `*T` | `*T` (read-only) / `*mut T`; `==` and `!=` only | ≈ |
| `[*]T` with `ptr + n`, `ptr - n`, ordering | the same, plus `p - q`; the only pointer with arithmetic | = |
| `*T` and `*[N]T` support subtraction | no: arithmetic is for `[*]T` only | − |
| `*[N]T`: indexing, slicing, `.len` through the pointer | indexing gives a pointer to the element; `ap*[i]`, `ap*.len` | ≈ |
| `[]T` slice | `*[]T`: a pointer to an array whose length isn't in its type; text is a `*str`, which reads as a `*[]u8` | ≈ |
| `ptr.*` needed only for whole values; fields reached through pointers (`p.x`) | nothing implicit: `p*.x`, `p*.m()`, `x&.m()` | ≈ |
| bounds checks on indexing and slicing, in Debug and ReleaseSafe | the same, in `debug` and `safe` | = |
| `arr[a..b]` with compile-time bounds is a `*[N]T` | `arr[a..b]` is that part of the array (a `[N]T`, so a copy as a value); `arr[a..b]&` is a slice | ≈ |
| slicing by length, `ptr[a..][0..n]` | `ptr[a..a + n]` | ≈ |
| `noalias` parameters | the same (`noalias dst: *mut []u8`), and checked at the call in `debug` and `safe` builds (a panic on overlap) | + |
| `volatile`, `allowzero`, `align(N)` | `*volatile T` (and `[*]volatile T`), and `align(N)` on variables, statics, struct fields and pointer types (`*align(16) T`, `[*]align(16) T`); no `allowzero` (`?*T` is the nullable pointer) | ≈ |
| sentinel-terminated pointers and slices `[*:0]u8`, `[:0]u8` | the pointer, as a type of the language named like a generic: `Ended(u8, 0)` (`c.str`), `Ended(?c.str, null)`; `p.len()`, `p.items()`, `Ended(T, s).within(slice)`. No sentinel-terminated slice | ≈ |
| `@ptrCast`, `@intFromPtr`, `@ptrFromInt` | `T.from(x)` between pointers and between pointers and `usize` | ≈ |

## struct, enum, union, opaque

| Zig | Nox | |
|---|---|---|
| `struct { a: T = default }`, field defaults | the same; a literal must set every field without a default | = |
| default (unspecified) layout | the same: fields may be reordered to save padding | = |
| `extern struct` | `struct.ordered { }`: declaration order with C's padding | ≈ |
| `packed struct` with a backing integer | `struct.packed { }` | = |
| anonymous struct literals `.{ ... }` | the same | = |
| tuples (`.{ 1, "x" }`, `.len`, `t[0]` at compile time, `++`) | tuple type `(A, B)`, literal `(1, "x"&)`, fields `t.0` | ≈ |
| `enum(u2) { a, b }`, explicit values, methods | no separate enums: a union whose variants have no payload, `union { a:, b: }`, with `union.tag(u2) { a: = 1 }` for the tag type and values, and methods | ≈ |
| enum literals `.name` | the same, also for union variants (`return .out_of_memory;`) | = |
| non-exhaustive enums (`_`) | `union.open(u8) { a:, b: }`: also holds the values it doesn't name | = |
| `@tagName(x)` | `u.tag_name()` (written with reflection) | ≈ |
| bare `union` (safety-checked active field) | every `union` is tagged and checked; `union.raw { }` is a C union | ≈ |
| `union(enum)` tagged unions | `union { }` | = |
| `extern union` | `union.raw { }` | = |
| `packed union` | none | … |
| `opaque {}` | `struct.opaque` | = |
| struct names inferred from the declaration | the same (`P := struct { }` is named `P`) | = |

## Blocks and control flow

| Zig | Nox | |
|---|---|---|
| blocks are expressions: `break :blk value` | labeled blocks `@blk { break @blk; }` don't have a value | − |
| shadowing is an error | shadowing is allowed | ≈ |
| unused locals, parameters and imports are errors; an unused function is never even analyzed | unused locals, imports and top-level declarations (not exported) are warnings; parameters aren't checked | ≈ |
| unreachable code is an error | a warning | ≈ |
| `switch` with ranges `1...5`, exhaustive, `else` | `1..=5`; prong bodies start with `do`, and no `,` between prongs (as `if { } else { }`) | = |
| labeled switch with `continue :sw value` | `continue @sw value` | = |
| switch captures `\|v\|`, `\|*v\|` | `.v => v: do`, `.v mut& => p: do` | = |
| `inline else` prongs | none | … |
| `while (c) : (i += 1)` continue expression | `with i := 0 while i < n { defer i += 1; }` | ≈ |
| `while` and `for` with `else`, loops as expressions | none | − |
| `while (it.next()) \|x\|` | `while it.next()? => x:` | = |
| `for (a, b, 0..) \|x, y, i\|` (lengths must match) | `for x: in a, y: in b, i: in 0..` (stops at the shortest) | ≈ |
| | `by step`, also negative: `for i: in 0..n by -1`, `for x: in xs by -1` | + |
| `for (items) \|*x\|` | `for p: in items mut&` (iterating a pointer or slice gives pointers) | ≈ |
| `inline for`, `inline while` | a `for` over a compile-time list is unrolled, no marker; no `inline while` | ≈ |
| `if (opt) \|x\|`, `if (eu) \|x\| else \|err\|` | `if x? => v:`, `if r.ok => v: ... else` | ≈ |
| `defer`, `errdefer` | `defer`, and labeled defers cancelled with `break @label` instead of `errdefer` | ≈ |
| `unreachable` | `builtin.unreachable()`, or `std.unreachable()` (which reports the caller's location); like `std.assert`, a panic in `debug`/`safe`, an assumption in `fast`/`small` | = |
| `noreturn` | `builtin.Never` | ≈ |

## Functions

| Zig | Nox | |
|---|---|---|
| `fn name(a: T) R { }` | `name := proc(a: T) -> R { };` (a procedure is a value bound to a name) | ≈ |
| `pub` makes a declaration visible to importers | `export { a, b }` lists them, in one place; a file without the list can't be imported | ≈ |
| `extern fn` | `extern name: proc(...) -> R;` | = |
| `export fn` (a C symbol for other languages) | `extern name := proc ...` | = |
| `callconv(.c)` | `.callconv(.C)`, `.callconv(.winapi)` | = |
| parameters are immutable; aggregates may be passed by reference | parameters are mutable copies | ≈ |
| | default argument values known while compiling, `b: i32 = 1`, and `caller_location()` as one | + |
| `anytype` parameters | generic declarations: `with T: type { f := proc(x: T) -> T { ... }; }` | ≈ |
| `comptime` parameters | parameters of type `type`, `compl T`, or of a compile-time-only type (`str`, `int`, `proc(...)`, `namespace`) | ≈ |
| function bodies are compile time only; `*const fn` pointers work at run time | the same: `proc(...)` is compile time only, `*proc(...)` works at run time, and calls through it are `f*(x)` | = |
| | procedure literals with inferred parameter types, `proc(a:, b:) -> { ... }` | + |
| `inline fn` | `proc.inline(...)` | = |
| `@call(.never_inline, f, args)` | `proc.noinline(...)`, on the procedure rather than the call | ≈ |
| `@typeInfo` on functions | `f.type.params`, `f.type.return_type` | = |

## Errors

| Zig | Nox | |
|---|---|---|
| error sets `error{ A, B }`, `anyerror` | errors are ordinary values of any type, usually a union: `union { alloc: AllocError, empty: }` | ≈ |
| error unions `E!T`, inferred `!T` | `Result(E, T)`, a union with `ok` and `err`; no inference | ≈ |
| `try x` | the same, and an error converts into a union variant holding it (Rust's `From`) | + |
| `catch` with a default | `r.ok orelse d` | ≈ |
| `catch unreachable` | `r.ok` (panics if it holds an error) | ≈ |
| `errdefer` | `@label defer cleanup();`, cancelled with `break @label;` on success | ≈ |
| `\|\|` merges error sets | nesting unions | − |
| error return traces | the same, in `debug` and `safe` builds (`try` sites and the `return` where the error started) | = |
| `main` returning an error prints it | the same, exit code 1 | = |

## Optionals

| Zig | Nox | |
|---|---|---|
| `?T`, `null`, `x orelse d`, `x.?`, `if (x) \|v\|` | `?T`, `null`, `x? orelse d`, `x?`, `if x? => v:` | = |
| `?*T` is the size of a pointer | the same | = |
| an optional index as `enum(u32) { none = maxInt(u32), _ }` | `?NonMax(u32)`, 4 bytes; also `NonZero(T)` and `NonNan(T)` (Rust's `NonZero`) | + |

## Casting

| Zig | Nox | |
|---|---|---|
| implicit widening of integers and floats | the same rules | = |
| `*T` → `*const T`, `*[N]T` → `[]T` | `*mut T` → `*T`, `*[N]T` → `*[]T` | = |
| integer → float implicitly when every value is exact (`u24` → `f32`) | the same, also in arithmetic (`u8 + f32` is an `f32`) | = |
| compile-time numbers coerce to any type that holds them | the same | = |
| payloads coerce into optionals and error unions | into optionals, and into any union with exactly one variant of that type | + |
| enum literals coerce to unions | the same (`.none`, `.{ .syntax = msg }`) | = |
| tuples coerce to arrays | the same | = |
| `@intCast`, `@floatFromInt`, `@intFromFloat`, `@floatCast` | `T.from(x)` for every number conversion, checked | ≈ |
| `@truncate` | `T.truncate(x)` | = |
| `@ptrCast`, `@intFromPtr`, `@ptrFromInt` | `T.from(p)`, which refuses a cast between typed pointers to a type with invalid bit patterns (`*u32` to `*bool`) | ≈ |
| `@constCast` | `(*mut T).unconst(p)`, the only way to drop read-only (`T.from` refuses) | = |
| `@bitCast` (same size, defined layout, no pointers) | `T.bitcast(x)`, same rules | = |
| peer type resolution (`if`, `switch`, arrays, ...) | for array literals, `a if c else b` and `orelse` | ≈ |

## Zero-bit types, result locations

| Zig | Nox | |
|---|---|---|
| `void`, `u0`, empty structs | `()` | ≈ |
| non-`void` results can't be discarded silently: `_ = f();` | `f();` is a warning, not an error; `_ = f();` discards on purpose | ≈ |
| result location semantics: `arr = .{ arr[1], arr[0] }` writes in place, so it doesn't swap | values are built first, then assigned: that swap works | + |

## comptime

| Zig | Nox | |
|---|---|---|
| `comptime` blocks, expressions, variables | no keyword: the compiler runs code wherever a constant is needed (constants, array lengths, compile-time parameters); a top-level statement (`check(...);`) always runs, like a container-level `comptime { }` | ≈ |
| namespace-level initializers are compile time | the same | = |
| `@setEvalBranchQuota` (1000 backward branches by default) | no limit | ≈ |
| generic types are functions returning `type` | the same, memoized: `List(i32) == List(i32)` | = |
| | generic methods on every instance: `List(T).push := proc(...)`, and constraints checked at each call | + |
| duck typing: a wrong type fails inside the generic code (`@compileError` by hand to do better) | the same by default, plus guards from `std`: `require(T.is.arithmetic())`, `require(T.has.method("area", proc(T) -> f64))`, checking names and signatures, reported at the call with why it failed; a trait is a predicate made of others | + |
| `std.debug.print` checks its format string at compile time | f-strings: checked by construction | ≈ |

## Assembly, atomics, async

| Zig | Nox | |
|---|---|---|
| inline `asm` (an expression with inputs, outputs, clobbers) | `builtin.assemble(text, inputs, Outputs, changes)` inside a procedure: the inputs a literal of registers (`.dx = port`) and `%[name]`s, the outputs a struct type the call gives, the clobbers a literal (`.{ .rcx = true }`, as Zig 0.15's); memory counts as changed unless `.memory = false`, and outputs never share a register with inputs (Zig's `=r` may) | ≈ |
| global assembly (`asm` in a container-level `comptime` block) | `builtin.assemble(text);` at the top level, the text usually from `builtin.read_file("x.s")`, or `.s` files on the command line; its procedures declared `extern` | = |
| atomics (`@atomicLoad`, `@cmpxchgStrong`, ...) | `builtin.atomic_load`, `atomic_store`, `atomic_rmw`, `atomic_cmpxchg` (and `_weak`), `fence`; `std.atomic.Value(T)` | = |
| `io.async(f, .{args})`, `io.concurrent`, `future.await(io)`, `future.cancel(io)` (Zig 0.16's `Io`) | `s.async(f, (args))`, `s.concur`, `fut mut&.await(s)`, `fut mut&.cancel(s)`, `s` a `std.Stream`: blocking, a thread pool, or an event loop of fibers (`stream.Evented`, on io_uring, IOCP, kqueue or `poll`); `s.select`, `Group`, `wait_for` | ≈ |

## Builtin functions

Zig has 128 `@` builtins. Nox keeps the compiler's builtins to the
few that Nox code can't express (declared in `lib/builtin.nox`); most of Zig's
become type properties or library procedures.

| Zig | Nox | |
|---|---|---|
| `@import` | `import`, an ordinary procedure `proc(path: str) -> namespace` | = |
| `@TypeOf(x)` | `x.type` | = |
| `@typeInfo(T)` | type properties: `T.kind`, `T.fields`, `T.variants`, `T.params`, `T.child`, `T.len`, ... | ≈ |
| `@typeName`, `@sizeOf`, `@alignOf`, `@bitSizeOf` | `T.name`, `T.size`, `T.align`, `T.bits` (numbers) | = |
| `@hasDecl`, `@hasField` | `T.has.decl("x")`, `T.has.field("x")` | = |
| `@field(x, name)`, `@FieldType` | `f.get(x)`, `f.value_type` with `f` from `T.fields` | ≈ |
| | `T.supports(.add)`: which operations a type accepts | + |
| `@This()` | `Self` inside declarations attached to a type | ≈ |
| primitive types can't get methods | every number type has its operators as methods (`a.add(b)`, `a.order(b)`), and a file can add methods to `i32` that stay local unless its `i32` is imported | + |
| primitive type names can't be shadowed | the same: `i32 := ...` is an error, except binding an extended `i32` (`i32 := import("m.nox").i32`) | = |
| `@Int`, `@Struct`, `@Fn`, ... (building types from descriptions) | none: types are built by procedures returning `type` | … |
| `@tagName`, `@unionInit` | `u.tag_name()`, `.{ .name = v }` | ≈ |
| `@offsetOf` | `f.offset`, with `f` from `T.fields` | ≈ |
| `@bitOffsetOf`, `@fieldParentPtr` | none | … |
| `@src()` | `builtin.caller_location()`, which as a default argument gives the caller's location | + |
| `@compileError`, `@inComptime` | `builtin.compile_error`, `builtin.compile_time` | = |
| `@compileLog` | `builtin.compile_log(f"...")`, a warning | = |
| `@embedFile` | `builtin.read_file("data.txt")`, a `str` | = |
| `@panic`, `@trap`, `@breakpoint` | `std.panic` (written in Nox), `builtin.trap`; no breakpoint | ≈ |
| `@as(T, x)` | `x: T = ...`, or a typed context | ≈ |
| `@addWithOverflow` and friends | `T.checked.add(a, b)`: an optional, null on overflow | ≈ |
| `@divTrunc`, `@divFloor`, `@divCeil`, `@divExact`, `@mod`, `@rem` | `/` truncates, `%` is the remainder; `std.math.div_floor`, `div_ceil`, `div_exact`, `modulo` | ≈ |
| `@min`, `@max`, `@abs`, `@sqrt`, `@sin`, ... | `std.math` (`min`, `max`, `abs`, libm) | ≈ |
| `@clz`, `@ctz`, `@popCount`, `@byteSwap`, `@bitReverse` | `std.math.clz`, `ctz`, `pop_count`, `byte_swap`, `bit_reverse` (written in Nox) | ≈ |
| `@mulAdd` | none | … |
| `@memcpy`, `@memset`, `@memmove` | `std.mem.copy`, `std.mem.set`, range assignment `dst[0..n] = src` | ≈ |
| `@call(.auto, f, .{args})` | `builtin.call(f, (args))` (no modifiers) | ≈ |
| `@branchHint(.cold)` | `builtin.branch_hint(.cold)`: `.likely`, `.unlikely`, `.cold` | ≈ |
| `@prefetch` | none | … |
| `@setRuntimeSafety` | `builtin.set_runtime_safety(b)` | = |
| `@setFloatMode` | none | … |
| `@export`, `@extern` | `extern name := proc ...`, `extern name: T` | ≈ |
| `@cVa*` (defining variadic functions) | none: only calling C's | − |
| `@atomic*`, `@cmpxchg*` | `builtin.atomic_*` | = |
| `@reduce`, `@shuffle` | `.sum()`, `.min()`, `.max()`, `.all()`, `.any()`; `v.shuffle([2, 0, 1])`, of one vector | ≈ |
| `@select` | none | … |
| GPU builtins (`@workGroupId`, `callconv(.spirv_kernel)`, `.spirv_vertex`, `.spirv_fragment`) | `proc.kernel(64)`, `proc.vertex`, `proc.fragment`, `builtin.gpu`, as WGSL | ≈ |
| wasm builtins | none | … |

## Build modes and illegal behavior

| Zig | Nox | |
|---|---|---|
| Debug, ReleaseSafe, ReleaseFast, ReleaseSmall | the same four, named `debug`, `safe`, `fast`, `small` (`-O fast`, `builtin.mode == .fast`) | = |
| `@setRuntimeSafety(false)` per block | `builtin.set_runtime_safety(false)` | = |
| illegal behavior: a compile error at compile time, a panic when checked | the same | = |
| checked: bounds, overflow, division by zero, `null` unwrap, error unwrap, inactive union field, casts that lose data, float → int out of range | the same list | = |
| `<<` overflow is illegal; `@shlExact` | Rust's rule: the shift amount must be below the bit width, bits shifted out are lost | ≈ |
| unchecked illegal behavior (in fast modes) | the same: a failed check becomes `__builtin_unreachable()` | = |
| single-threaded builds | none: threads are a library (`std.thread`) | ≈ |

## Memory

| Zig | Nox | |
|---|---|---|
| no default allocator: allocating code takes an `Allocator` | the same, with Zig's interface (context pointer and a vtable of `alloc`, `resize`, `free`) | = |
| `c_allocator`, `FixedBufferAllocator`, `ArenaAllocator`, `std.testing.allocator` | the same | = |
| `DebugAllocator`, `FailingAllocator` | the same (the debug allocator catches double and foreign frees and reports leaks) | = |
| `smp_allocator`, `page_allocator` | `std.heap.allocator`, after `smp_allocator`'s design (size classes cut from slabs, a slot per thread behind a lock), with a cache of each thread's own and freed page blocks kept for reuse; no page allocator of its own | ≈ |
| out of memory is an error, `error.OutOfMemory` | `AllocError.out_of_memory` | = |

## Standard library

| Zig | Nox | |
|---|---|---|
| `std.Io.Writer` / `std.Io.Reader`: non-generic interfaces with the buffer in the interface and a vtable (`drain`, `stream`) | `std.io.Writer` / `Reader`, the same design with a smaller vtable (`drain`, `read`) | ≈ |
| `Writer.fixed`, `Writer.Allocating`, `Reader.fixed`, `file.writer(io, &buffer)` then `.interface` | `Writer.fixed`, `io.Allocating`, `Reader.fixed`, `file.writer(s, buffer mut&)` then `.writer` | = |
| `w.print("{d}", .{x})` | `w.print(f"{x}")` | ≈ |
| `ArrayList(T)` (unmanaged), `[]u8` for strings | `List(T)` (unmanaged), plus `String` (UTF-8 checked) | + |
| `AutoHashMap`, `StringHashMap`, contexts for custom keys | one `HashMap(K, V)` that hashes any key through its type (`*str` by contents) | ≈ |
| `std.sort.pdq`, `std.sort.block` (stable) | `std.sort.sort_by` (introsort), `stable_sort_by` (merge sort, takes an allocator), `insertion_sort_by` (stable) | ≈ |
| `std.fmt.parseInt`, `parseFloat` | `i32.parse(text)`, `f64.parse(text)` (methods) | = |
| `std.Io` (files, directories, processes, the network, sleeping, clocks, all taking an `io`) | `std.Stream` (`Stream.blocking()`, `stream.Threaded`, `stream.Evented`), taken by `std.fs`, `std.process`, `std.net`, `std.time` | = |
| `std.posix`, `std.Thread`, `std.atomic`, `std.json` | `std.os` (on x86-64 and AArch64 Linux without the C library, unless the program uses C), `std.thread`, `std.atomic`, `std.json` | ≈ |
| errors: one global error set, `anyerror` | `std.Error`, a union of the library's errors (12 bytes, payloads kept); `try` puts each into its variant | ≈ |

## Compilation, C, targets

| Zig | Nox | |
|---|---|---|
| `@import("builtin")`: target, OS, optimize mode, ... | `builtin.target` (`.os`, `.arch`, `.endian`, `.pointer_bits`) and `builtin.mode` | = |
| a file is a struct (it can have fields) | a file is a namespace | ≈ |
| no prelude: `const std = @import("std");` and full names | the same, plus `using std.prelude;` for the everyday names (`print`, `Error`, `Result`, `Allocator`, ...) | + |
| `@import("root")`, `std_options` (with a `panic` handler) | `import("root")`; `options := std.Options{ ... };`, exported by the root file | = |
| entry point `main` | `main`, which may return a `Result` or take `argv` | = |
| `build.zig`: a program that describes the build | `build.nox`: a list of programs with their options, and of steps, which is read and never run (`nox build`, `nox build NAME`); the work of a step is an ordinary Nox program | ≈ |
| `addRunArtifact`, `addOutputFileArg`, `addFileArg`: what a step reads and writes is wired up by hand | `.makes` names what a step writes; the standard library notes what it reads | + |
| the `build.zig` of a dependency runs on your computer | the steps of a package never run: it comes with what they make | + |
| `build.zig.zon`, `zig fetch --save` | `build.nox` names the packages, by address and hash or by path; `nox fetch --save NAME URL` | = |
| `c_int`, `c_long`, ... | `c.int`, `c.long`, ... from `import("c")`, distinct types | ≈ |
| `zig translate-c` on headers, from the command line or `build.zig` (`@cImport` is gone since 0.17) | `import("stdio.h")`: the header translated into a namespace (functions, variables, structs, unions, enums, typedefs, constant macros); what can't be expressed is an error only when used | = |
| `zig translate-c` on `.c` files | `nox translate-c`: C functions become Nox, literally, with the C names; variadic and `setjmp` functions stay in a `.c` file built beside them | = |
| C pointers `[*c]T` | none: `[*]T` and `?*T` | − |
| calling extern variadic C functions (`printf`) | `extern printf: proc(format: [*]u8, ..) -> c.int;` (Nox procedures stay non-variadic) | = |
| export a C library | `nox build --lib` / `--shared` | = |
| own code generators (x86-64, AArch64, WebAssembly) and LLVM for the rest | own code generator and optimizer for x86-64, AArch64 and WebAssembly; C for a C compiler for the rest, or with `--backend c` | ≈ |
| linking Zig objects with C objects | the same | = |
| `-target` cross-compilation, with a libc for every target | `--target ARCH-OS`; only programs for Linux (x86-64, AArch64), x86-64 Windows, macOS on Apple silicon and WebAssembly that use no C need no C compiler for that target | ≈ |
| `-fqemu`, `-fwine`, `-fwasmtime` to run foreign binaries | `run` / `test` use the emulator for the target when one is installed | = |
| linking C sources and libraries (`zig build-exe main.zig x.c -lc -lfoo`) | `nox build main.nox x.c -l foo` | = |

## Style and source

| Zig | Nox | |
|---|---|---|
| `camelCase` functions, `TitleCase` types, `snake_case` variables | `snake_case` procedures and variables, `TitleCase` types | ≈ |
| 4 spaces, about 100 columns | the same in `lib/` and the docs | = |
| `zig fmt`: a trailing `,` puts one item per line | `nox fmt`: the same rule for `,` and `;`; a block holds one short statement (`if c { x = 2 }`) or one statement per line | = |
| `usingnamespace` (removed in 0.15) | `using ns;` in a block, and `with using ns { }` for one block | + |
| UTF-8 source, LF lines | UTF-8 | = |
