# Why Nox is the way it is

The choices that set Nox apart, or that it deliberately borrowed, from Zig,
Odin, Rust and C. Each is a short position; [Nox and Zig](zig.md) goes
through Zig feature by feature, and [the
blogs](https://neperion.github.io/noxlang/blog/index.html) argue some of
them at length.

## The list

- **No hidden procedure calls.** Syntax never calls a procedure the reader
  can't see: a procedure of the program or of a library runs where a call
  is written, and nowhere else. That is why operators can't be given a
  meaning, `for` doesn't call a type's `next`, nothing is freed or copied
  by a method at the end of a block, `f"{x}"` doesn't look for a `format`,
  `try` and conversions never call a `from`, and a default has to be known
  while compiling. One thing isn't written at the place: a check that
  fails (an index out of bounds, an overflow) ends in the program's panic
  handler. `tests/lang/no_hidden_calls.nox` holds the language to it.
- No variadic procedures. `print` / `println` take one value; formatting
  belongs to f-strings.
- Procedures run at compile time wherever a constant is needed, without a
  `comptime` keyword, and loops over compile-time lists unroll without an
  `inline` marker.
- No code runs before `main` (Zig, Rust, C; not C++, Go, D): constants
  and `static`s are data known while compiling, so there is no start-up
  order to get wrong, no library constructor, and nothing that runs on a
  chip before it is set up. Run-time setup is a call in `main`.
- Shadowing is allowed, and unused variables are not errors.
- Taking an address and dereferencing are explicit (`x&`, `x mut&`, `p*`),
  everywhere: method receivers, field access (`p*.x`), indexing
  (`ap*[i]`), slicing (`arr&[a..b]`), string literals (`"hi"&`) and
  procedure pointers (`f*(x)`). Without `&`, `arr[a..b]` is a copy.
- Values that don't store their size (`str`, `[]T`, `proc(...)`) exist
  only at compile time, like `int` and `type`; at run time they are
  behind pointers, and the pointer is always visible in the syntax.
- `==` doesn't compare slices (nor values containing them): use
  `a.eq(b)` for contents or `.ptr` for identity. Nox has no operator
  overloading, so `==` never runs code that a type's author wrote.
- Types are nominal: two `struct { }` with the same fields are different
  types (anonymous `.{ }` literals are structural).
- Tests are top-level procedures named `test...`, with no special syntax.
- A compile-time value is always a constant in runtime code: a local of
  type `type`, `int`, `str`, `proc(...)` or `namespace` can't be assigned,
  even inside a loop unrolled at compile time. Only code run by the
  compiler (a procedure called for a constant) has compile-time variables,
  as in C++'s `constexpr` functions and Rust's `const fn`. (Zig's
  `comptime var` has no equivalent.)
- Closures, but only while the procedure they are written in runs (decided
  2026-12-08): a procedure literal may use the locals of the
  procedure it is written in, by reference, but it has no address, so it
  is only called there or passed down to procedure parameters (Swift's
  non-escaping closures, with nothing allocated). A closure that outlives
  its procedure would need hidden memory; pass a context explicitly
  instead (a struct with a method, `builtin.call(f, args)`). A closure
  that writes a local can't be given in a call that also passes a pointer
  into that local (Swift's exclusivity, checked at compile time).
- A struct literal must set every field that has no default: leaving one
  out is an error, never a silent `undefined`. A field that may start
  without a value says so, with `= undefined` as its default.
- Not wanted from Zig: doc comments (`///`), multiline strings, immutable
  locals (every runtime local is a variable), blocks and loops as
  expressions (`break @blk value`, loop `else`). [Nox and Zig](zig.md) compares the two
  languages feature by feature.
- Spacing never matters: `*` and `&` after an operand are decided by the
  next token, and for `x*(...)` / `x*-y` by the type of `x`.
- Pointer arithmetic and ordering only exist on many-item pointers `[*]T`.
- Plain structs have no fixed layout (as in Rust and Zig); `struct.ordered`
  and `struct.packed` do. The name says what it guarantees (C#'s
  `Sequential`), rather than naming C (Rust's `repr(C)`, Zig's `extern`).
- A file shares only what its single `export { ... }` lists, and a file
  without that list can't be imported.
- Builtin type names (`i32`, `bool`, ...) can't be declared again, but can
  be extended with methods that stay where they are written and travel with
  the extended type (`i32 := import("m.nox").i32;`).
- As much as possible is written in Nox rather than built into the
  compiler: printing, panics, allocators, the operators' methods on
  numbers, `builtin.Never` (the empty union). Builtins are ordinary
  procedures with types (`import`, `read_file`, `assemble`, ...).
- Wrapping and saturating arithmetic are namespaces of procedures, not
  operators (`using u32.wrapping; add(a, b)`), so the mode of a whole
  computation is chosen once and stays visible.
- `builtin.caller_location()` as a default argument records where the
  caller is, so `std.panic` and `std.assert` are plain Nox procedures that
  still report the line that called them.
- Build modes, error return traces and `builtin.target` follow Zig; the
  facts about a target that Nox builds through C come from its C
  compiler.
- `extern` reads both ways: `extern f: proc(...)` uses a C function,
  `extern f := proc ...` gives one to C. And `import("x.h")` reads a C
  header like a Nox file: `import` stays one procedure.
- One standard layout (`nox fmt`), decided by trailing separators, as in
  Zig.
- Assembly is one builtin, `builtin.assemble`, as Zig has one `asm`: at the
  top level, global assembly from text (usually a file read at compile
  time); inside a procedure, inline assembly whose operands are a literal
  of registers and a struct type of outputs, instead of GCC's constraint
  strings or Rust's `in(reg)` (decided 2026-12-13, after the kernel and
  firmware showcases called a procedure per instruction).
- `Result(E, T = ())` puts the error first so the success type can default
  to `()`.
- Guards on generic code are ordinary library code, not syntax: one
  `require(ok)` and predicates returning `bool`; checks on members compare
  names and signatures, so a trait is a predicate made of others, and a
  failing one explains itself through the predicates that were false.
- `std.Error` is a union of the library's errors, so `try` works on any
  library call through the ordinary rule (an error goes into the variant
  holding its type), with no hidden conversion calls. It holds no text
  (no message variant, no `*str` payloads), so it stays 12 bytes and
  never allocates; `describe()` gives the words, and an application's own
  failures go in its own union, as in Rust.
- The standard library follows Zig's layout (`mem`, `heap`, `io`,
  `testing`, ...).
