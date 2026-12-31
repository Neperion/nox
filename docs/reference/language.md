# Nox language reference

The precise rules of Nox, as implemented by `nox`. The standard library
has its own [reference](stdlib.md), and so do the command line and the
build ([tooling](tooling.md)). For the language by example, see the [tour](../learn/tour.md). The lexical rules, operator precedence and builtin
types are defined as data in `grammar/*.json`. Nox compiles to machine
code, or to C (GNU C11) for gcc or Clang; the rules are the same.

## Lexical structure

- Source files are UTF-8. Tokens are separated by spaces, tabs and line
  ends (LF or CR LF); no other character is whitespace, and outside
  literals and comments only ASCII is allowed (a no-break space or a
  letter like `é` there is an "invalid character" error).
- Comments: `//` to the end of the line. There are no block comments, and
  no token spans two lines, so every line can be tokenized on its own.
- Identifiers: `[A-Za-z_][A-Za-z0-9_]*`, or any text as `@"my identifier"`.
- Labels: `@name` and string labels `@@"Some label"`.
- Integers: `98222`, `0xff`, `0o755`, `0b1010`, with `_` between digits.
- Floats: `1.5`, `123.0e+77`, `1e9`, hex floats `0x103.70p-5`.
- Characters: `'a'`, `'💯'`, `'\x65'`, `'\u{1f4a9}'`: one Unicode code
  point. A `char` where one is expected or nothing says otherwise, a number
  where a number is (see [Characters](#characters)).
- Strings: `"text"` with escapes `\n \r \t \\ \' \" \{ \} \0 \xNN \u{N}`.
  `\u{N}` must be a character (up to 10FFFF, not a surrogate).
  Raw strings: `` `C:\path` `` -- no escapes; a doubled backtick is one backtick.
- Format strings: `f"x = {x}, hex {x#x}, {x = }"`. Inside `{ }` goes any
  expression, optionally followed by `#spec`. A trailing `=` prints the
  expression text first (`{x = }` prints `x = 5`). A lone `}` is literal;
  write `\{` for a literal `{` (Python's `{{` is an error that says so).
  When every value in it is known at compile time, an f-string is a
  string value like a literal (`f"..."&` is a `*str`), which converts
  to a `Format` as every string value does; otherwise it is a
  `Format` (see "Format strings at run time"). What a top-level constant
  holds is worked out while compiling, so there a constant's fields and
  items and what a call returns are known too: `TITLE := f"at {SKY.at}";`
  is a string. Its methods are a
  `Format`'s either way: `f"...".allocate(a)`, `.write_to(buf)` and
  `.len()` don't depend on what is known.
- Keywords: `align and break by compl continue defer do else export extern
  false for if in linksection mut namespace noalias null or orelse proc return
  static struct switch true try undefined union using volatile while with`
  (grammar/lexicon.json).

### Semicolons

Every statement ends with `;`, with two exceptions, and nothing else is
optional:

- a statement that *is* a braced list, or ends with its own: a `{ }`
  block, `if`/`else`, `while`, `for`, `switch`, `with`, `defer { }`, and
  the `export { ... }` list, which takes none (`switch x { ... };` is an
  error: the `;` would be an empty statement);
- the last statement before a block's closing `}`, which is what makes the
  short form `if cond { x = 2 }` possible.

Everything else takes its `;`, including declarations whose value ends
with a brace (`f := proc() { ... };`, `S := struct { ... };`,
`p := .{ .x = 1 };`): the brace belongs to the value, an expression, and
the `;` ends the declaration, at the top level as in a procedure. An empty
statement (`;;`) is an error.

The `;` can't simply be dropped at line ends: a statement can continue on
the next line (`x := a` then `-b`, `f(x)` then `[i]`), so without it the
parser would have to guess, as JavaScript's automatic semicolons do. It
also carries the layout: in a `{ }`, a `;` after the last statement is what
tells the formatter to put one statement per line.

### Standard format

`nox fmt` writes code in one layout, decided by a single rule: a `{ }`,
`( )` or `[ ]` whose last item ends with its separator (`;` or `,`) is
written one item per line; without that trailing separator it is written
on one line. A statement ending with a block (`if c { }`) counts as ended.

```nox
if cond { x = 2 }              // short form: one statement, no `;`
if cond {                      // expanded form
    x = 2;
}
p := Point{ .x = 1, .y = 2 };  // one line
p := Point{
    .x = 1,
    .y = 2,                    // trailing `,`: one field per line
};
```

A table of numbers keeps its rows and columns: a `[ ]` that holds only
numbers and characters (or lists of them), with a trailing `,` and several
to a line.

```nox
WEIGHTS := [
     1,  4,  7,
    10, 40, 70,
];
```

Several `;`-separated statements on one line are accepted but are bad
style (`nox fmt` warns): a block holds either one short statement or one
statement per line. Indentation is 4 spaces, empty braces keep one space
inside (`{ }`, `.{ }`, `union { }`) while empty parentheses and brackets
have none (`()`, `[]`), blank lines are kept (at most one in a row), and
comments stay where they are. Spaces around operators follow their role: `a + b`, `-x`, `p*.x`,
`x mut&`, `[*mut]u8`. The formatter only rewrites a file whose syntax tree
it leaves unchanged.

## Declarations

`:` is the declaration operator: every declaration has a `:`, and every `:`
declares. A name written without one refers to something that already
exists. The same rule covers every place a name is introduced:

| Declares (with `:`) | Refers to an existing name (no `:`) |
|---|---|
| `x := v`, `x: T = v`, `x: T;`, `x:;` | `x = v` |
| parameters `a: i32`, fields `x: f32`, variants `none:` | |
| `for i: in 0..n` | `for i in 0..n`: assigns each item to the existing `i` |
| `if e => v: { }`, `.circle => r: do` | `if e => v { }`, `.circle => r do`: assigns to the existing `v`, `r` |
| `with T: type { }`, `with x := v { }` | |

`_` is a sink that always exists: any value can be assigned to it, and it
can never be read. Since it exists, it is never declared: `_ = f();`,
`for _ in 0..3`, `if x? => _ { }`, `(a:, _) := pair`. Writing `_ :=`,
`for _: in` or `=> _:` is an error. (A parameter written `_: T` is the one
exception: a parameter list only has the `name: T` form.) A local whose
name starts with `_` is an ordinary variable that is allowed to go unused.

```nox
name := value;          // inferred type
name: Type = value;     // explicit type
name: Type;             // undefined until assigned (locals only); also `= undefined`
name:;                  // type taken from the first assignment
static name: T = v;     // mutable global / persistent local (`static name := v;`: of the value's type)
static.thread n: T = v; // one per thread (C's _Thread_local)
static.group n: T;      // a GPU kernel's workgroup memory (see GPU kernels); also `= undefined`
extern name: Type;      // C symbol (extern "lib" name: T; links -llib if used, imports from the module "lib" on wasm32-freestanding)
extern name := proc...; // a procedure exported as the C symbol `name`
x: align(16) T = v;     // a variable aligned to 16 bytes (also statics, fields)
static b: linksection(".dma") T = undefined;  // a global in a linker section
```

- **Top level** declarations are order independent and **constant**, and
  their value must be known at compile time. Ordinary procedures can be
  called for that: they are run by the compiler, arrays and structs
  included (`PRIMES := primes(10);`, with `out[i] = n;` and `p.x += 1;`
  in its body), and so is what is indexed from them (`[PRIMES[3]]u8`).
  Literal data built from constants (`TABLE := [1, 2, 3];`) is also
  accepted. `static` declares a mutable global; its first value must be
  known at compile time too.
- **No code runs before `main`** (as in Zig, Rust and C; unlike C++, Go
  or D): every global is data that C sets before the program starts, so
  the order of declarations never matters, and nothing runs on a chip
  before it is set up, or in a library before its host calls it. A value
  only known when the program runs (`N := count + 1` with a `static
  count`, an f-string of statics, a call that reads a `static` or a file)
  is an error that says so; compute it in `main`, or in an `init`
  procedure that `main` calls. What a procedure run while compiling may
  put in a global, besides numbers, strings and structs: the address of a
  `static` or of a slice of one (`direct_writer(stdout, buffer mut&)`,
  set by C like `&buffer`), the address of a constant (that constant
  itself), and a pointer made from a number (`std.mem.empty(T)`, a
  register). It can't read or write a `static` through such a pointer:
  its value exists only in the running program. It may allocate, as in
  Zig: `Allocator.alloc`, `realloc`, `create`, `free`, `destroy` and
  `mem.copy` work on memory of the compiler's (whichever allocator is
  passed), so a `List` can grow and a parser can build its tables
  (`DATE := regex.must(std.heap.allocator, pattern);` compiles the
  pattern while building, and a bad one is a build error); what the
  constant still points at becomes read-only data of the program, which
  nothing may free. A global whose value
  uses itself (`a := b + 1; b := a + 1;`) is an error ("depends on
  itself"). Constants are read-only memory (writing to one through a
  converted pointer crashes). Nothing is zero-initialized implicitly: a
  `static` needs a value, and `name: T;` without a value is an error at
  top level (except `Name: type;`, a type defined later, and `extern`).
- **A statement at the top level** (a call: `std.assert(T.size == 8);`)
  runs at compile time, in every file the program loads (Zig's
  `comptime { }` blocks): for compile-time checks and `builtin.assemble`.
  A check failing in a library procedure is reported at that line. A value
  it leaves is discarded with a warning; keep one in a constant instead.
- **Locals that nothing changes.** A local whose initial value is known
  at compile time stays known wherever it is read, like a constant, as
  long as nothing in the procedure changes it: it is never assigned
  (`x = ...`, `x += 1`, `x.f = ...`, a `for` or `=>` that assigns to the
  existing `x`), its address is never taken (`x&`, `x mut&`, `x.f&`,
  `x[&]`; even a read-only one, which `unconst` could write through),
  and no `switch` arm takes it by reference. That holds for the whole
  body, nested procedures and `defer`s included: a change after the read
  still makes `x` an ordinary run-time variable (Zig's `const` and `var`,
  told apart by the code instead of a keyword). So
  `os := builtin.target.os; if os == .windows { ... }` picks its branch
  while compiling (the other one isn't compiled, nor linked),
  `n := u32.size; buf: [n]u8;` is a `[4]u8`, and `x: f64 = 128.5;
  i8.from(x)` is the compile error a constant would give, not a run-time
  panic. It converts like a constant too (`a: u32 = 1; b: u8 = a;` is
  accepted, since 1 fits), but an operator takes its type, not its value:
  with `c: u8`, `a + c` is an error, as it would be if `a` changed. Its type doesn't change: declared, or decided
  by its uses (see "Types of untyped locals"). Parameters are never
  known.
- **Uninitialized locals.** `x: T;` declares a local whose value is
  undefined (like Zig's `= undefined`; the C variable isn't initialized).
  Reading it before it is assigned on every path is a compile error:

  ```nox
  x: i32;
  if c { x = 1; }
  print(x);              // error: 'x' is used before it is initialized
  ```

  The check is deliberately simple. Assigning the whole variable counts
  only on the paths that do it, and a loop body may run zero times.
  Writing **any** field or element (`p.x = 1`, `buf[i] = 0`), or handing
  out its memory (`buf mut&`, `buf mut&[..]`), counts as initializing the whole
  variable from then on, even inside a loop or a branch. That keeps
  fill-a-buffer loops legal, but it means the compiler doesn't catch a
  partly written struct or array: the unwritten parts stay undefined.
  `buf.len` of an array and `x.type` are not reads. What leads to the
  place handed out is read, though: `p` in `p*.x mut&`, a slice `s` in
  `s[..2]` and `s.len`, an optional `x` in `x? mut&`, a union `u` in
  `u.name mut&`, the index in `a[i] mut&`. Use `std.mem.zeroes(T)` for a
  zeroed value.
- **`undefined`** is not a value but the absence of one, only ever
  assigned: `x: T = undefined;` is `x: T;`, and `x = undefined;` makes a
  local undefined again, so reading it before the next assignment is the
  same compile error. Through a pointer, `p* = undefined;` does the same
  to what `p` points to, and when a procedure's body does it to a
  parameter among its own statements (not inside a branch), each call
  leaves the variable passed as `x mut&` undefined, unless the body then
  gives it a whole new value, `p* = value;`, also among its own statements
  and with no `return` or `try` in between that may skip it. Every `drop`
  ends with `this* = undefined;`:

  ```nox
  list mut&.drop(a);
  print(list.elems.len); // error: 'list' is used after it was made undefined
  list = .{ };           // assigned again: usable
  ```

  A parameter itself made undefined the same way (`p = undefined;` among
  the body's own statements) says that the procedure frees what `p`
  points to: after each call, the variable passed as the argument is
  undefined. `Allocator.free` and `Allocator.destroy` end that way, so
  `a.free(s); a.free(s);` and `a.destroy(node); print(node*.value);` are
  errors (the note names the procedure that freed it); a procedure of
  your own that frees its parameter ends with the same line to give its
  callers the check.

  What was made undefined is followed through the whole procedure, not
  only to a plain read of the variable:

  ```nox
  s.list mut&.drop(a);
  print(s.list.elems.len);     // error: a field

  this*.list mut&.drop(a);
  return this*.list.elems.len; // error: behind a pointer

  list mut&.drop(a);
  try list mut&.append(a, 1);  // error: `append` reads the list first

  { defer list mut&.drop(a); }
  print(list.elems.len);       // error: the block's `defer` dropped it

  for k: in 0..3 {
      try list mut&.append(a, k);  // error: dropped by the turn before
      list mut&.drop(a);
  }
  ```

  Handing a variable to a procedure as `x mut&` may be how it gets a
  value, so that is an error only when the procedure's body reads what the
  pointer points to before it writes any of it (read from the body, up to
  four calls deep), or leaves it undefined again (a second
  `drop`). The same goes for a variable that never had a value
  (`list: List(i32); try list mut&.append(a, 1);`).

  What is undefined on one path only (`if c { list mut&.drop(a); }`) is an
  error to use where the paths have met again. Inside another branch
  (`if !c { try list mut&.append(a, 1); }`) only a plain read of a whole
  variable is one: the compiler doesn't compare conditions.

  Only what the compiler sees within one procedure counts, and only
  places it can name: not an item of an array (`lists[i] mut&.drop(a)`),
  nor a variable that a closure uses. What a pointer leads to counts as
  assigned again once something else that may point there is written or
  handed to a procedure. For copies of a pointer, see Lifetimes under
  Statements.

  A `static` (global or local, `static.thread` too) may also start
  undefined: `static buffer: [4096]u8 = undefined;` takes no bytes in the
  executable; reading it before writing it is then the program's mistake.
  It holds zeros in every build mode, since no code runs before `main` to
  fill it. A local made undefined (`x: T = undefined;`, `x = undefined;`)
  is overwritten with `0xAA` in `debug` and `safe` builds (as in Zig), so
  a read the compiler couldn't see stands out.
- **Local** declarations are ordinary mutable variables. A local whose value
  is a type, procedure or namespace, or that is declared `x: int = ...`, is a
  compile-time constant instead.
- **Inference** (Rust-like): a local initialized with an untyped number,
  `x := 0` or `x := 1.5`, gets its type from how it is used: assigned to or
  from a typed variable, passed as an argument, used as an index (`usize`),
  combined with a typed operand, returned, ... Locals that meet each other
  share their type, and all the uses must agree on it (see "Precise
  rules"). If nothing decides, integers are `i32` and floats `f64`
  (so `x := 5000000000` is an error: write `x: i64 = ...`). Untyped values
  outside variables (`println(5)`) also default to `i32`/`f64`.
- **Array literals** take the common type of their elements (Zig's peer
  type resolution): `[1, x]` with `x: u8` is `[2]u8`, `[1, 2.5]` is
  `[2]f64`, and pointers to arrays of different lengths meet as a slice
  pointer (`[[1, 2]&, [3]&]` is `[2]*[]i32`, `["ab"&, "abc"&]` is `[2]*str`). Elements that don't convert to a common
  type are an error. A local initialized with an array of untyped numbers
  (`a := [1, 2, 3]`, `b := [n, 5]`) infers its element type from uses,
  like a number.
- Plain `=` never declares: `x = 1` on an undeclared `x` is an error.
- `Type.member := value` attaches a declaration to a type (methods,
  associated constants and nested types). `Self` refers to that type.
  In a procedure that goes for the types it declares itself and for the
  builtin ones (below): what is attached to another type is there for the
  whole program, so it is written at the top level of a file.
- **Builtin names**: the builtin types (`i32`, `f64`, `bool`, `str`,
  `type`, `int`, `namespace`, and every `i` or `u` followed by digits:
  `u3` is a type, `u200` and `u07` are not but are reserved too), `Self`
  and `import` can't be declared again: not as constants, variables,
  parameters, captures or generic parameters. `i32` always means the
  builtin type. Quoted, such a name is a name of its own, as in Zig:
  `@"i32" := u8;` declares `@"i32"` (read back as `@"i32"`, exported and
  imported as `m.@"i32"`), and a plain `i32` on the same line is still
  the builtin. Builtin types
  can be extended: `i32.clamp := proc(...)` adds to the `i32` of the scope
  where it is written (the declaration makes that scope's own `i32`), and
  is visible only there. Another file gets that `i32` with
  `i32 := import("m.nox").i32;` (the only way to bind a builtin type's name,
  and only to that same type: every `i32` is the builtin one, perhaps
  extended; `m` must export its `i32`) or
  `using import("m.nox");`; extending it again
  chains the two. Declarations attached to other types are visible
  everywhere.
- Destructuring: `(a:, b:) = tuple;` declares, `(a, b) = pair;` assigns.
  It works on tuples, arrays and structs (their fields in order, leaving
  out `()` fields), and the same targets go after `=>` and in a `for`
  (`for (a:, b:) in pairs`). Assigning writes the targets without reading
  them, so `a: i32; b: i32; (a, b) = pair;` initializes both, and writing
  a field (`(p.x, b) = pair`) initializes it from there on, as `p.x = v`
  does. The value is read first: `(a, b) = (b, a)` needs both set.
  A literal takes the type of what it is written to (`(b, p.x) = (5, 1)`);
  the parts of any other value need to have it already.
- **A type after every `name:`.** Wherever `name:` declares a name, a type
  may follow it, and it means the same everywhere: a local
  (`x: u8 = 1;`), a part taken apart (`(a: i32, b:) = pair;`, `for (a:
  i32, b:) in pairs`), a capture (`x? => v: i32`, `.x => v: i32 do`,
  `for i: u8 in 0..10`), a parameter. Where the value already has a type,
  the declared one must be it (`'b' is declared 'i32', but its value is
  'f64'`); a literal takes the declared type instead
  (`(e: u8, f: u8) = (1, 2);`, `for n: usize in [0, 2]`).
- **Alignment.** `align(N)` before the type of a local, a `static` or a
  struct field raises its alignment to `N` bytes (a power of two, at least
  the type's own): `buf: align(64) [256]u8;`. A field's alignment counts in
  its struct's layout (`T.align`, `T.size`). It is not part of a value's
  type, but pointers carry it: `x&` of such a variable or field is a
  `*align(N) T` (see Types). Anywhere else (a parameter's type, say) it is
  an error.
- **Linker sections.** `linksection(name)` before the type of a global
  (a `static`, a constant, or a `static` in a body) puts it in that
  section of the object file, for the linker script to place: `static
  buf: linksection(".dma") [512]u8 = undefined;`, `LUT:
  linksection(".rodata.lut") [256]u8 = table();`. It goes before or after
  `align(N)`, and the name is a string known at compile time; `""` means
  no section, so a condition can choose (`linksection(".vector_table" if
  cortex_m else "")`). Such a global is compiled even if nothing in the
  program names it (the linker script does; one in a `namespace { }` only
  if something names it), and its value is data: one
  only known when the program runs is an error. Procedures take it as a
  modifier, beside `callconv`: `proc.linksection(".ramfunc")(x: i32) ->
  i32 { ... }`. `linksection` is a keyword (Zig's word), so that
  `section` stays an ordinary name. Locals, fields, parameters and
  `static.thread` variables have no section.

## Types

| Type | Meaning |
|---|---|
| `i8`..`i128`, `u8`..`u128`, `iN`/`uN` | integers (odd widths are stored in the next C type) |
| `isize`, `usize` | pointer-sized integers |
| `int` | compile-time integers only: the type of integer literals and of constants computed from them |
| `char` | a character: one Unicode code point, 4 bytes (`?char` too). Not a number (see [Characters](#characters)) |
| `str` | text: bytes that are valid UTF-8, the type of string literals (compile time only; `*str` is a runtime string, and also a read-only `*[]u8`; see [Text and bytes](#text-and-bytes)) |
| `f16`, `f32`, `f64`, `f80`, `f128` | floats; `f16` exists everywhere, each operation rounded to `f16` (C's `_Float16`, or its 16 bits computed in `f32` where the C compiler has none: Clang 18 on wasm32; a `Vec` of them needs `_Float16`); `f80` is the x87's format (C's `long double` on x86) and `f128` IEEE quad (`__float128` on x86, a quad `long double` on AArch64 and RISC-V Linux and on WebAssembly); both exist on every target, and where the C compiler has no such float (`f80` off x86; `f128` on macOS and Windows on Arm, 32-bit Arm and RISC-V) the generated C keeps their bits and calls std/start/compiler_rt_64.nox for their arithmetic, comparisons and conversions, correctly rounded (decided 2026-12-14). `i128`/`u128` exist on every target too (in two 64-bit halves where the C compiler has no 128-bit integer, as GCC on 32-bit processors). Untyped float constants (literals and what is folded from them) are exact while folded and have `f128` precision (like Zig's `comptime_float`); a constant too large for its type is an error, and `f32` arithmetic at compile time is rounded to `f32` like at run time |
| `bool`, `()` | booleans, the unit type |
| `union { }` | a union without variants: no values. It is the return type of what never returns (`builtin.Never`, used by `std.panic`, `exit`, and the type of `return`/`break` in expressions) and converts to every type, so `x? orelse std.panic("...")` works |
| `type` | the type of types (compile time only) |
| `namespace` | the type of modules and `namespace { }` values (compile time only) |
| `*T`, `*mut T` | pointer to one item (read-only / writable); only `==` / `!=`. No pointer is ever null (slices included; `?*T` is the one that may be): `(*T).from(0)` is an error, and converting a run-time 0 panics (`null pointer`) in checked builds |
| `*volatile T`, `*mut volatile T`, `[*]volatile T`, `*volatile []T` | a pointer whose every read and write happens, in order, none merged or left out (memory-mapped hardware: `(*mut volatile u32).from(0x4000_0000)`). `*T` converts to `*volatile T`, never back, and an address taken through it is volatile too (`p*.count&` is a `*volatile u32`). A `struct.packed` of 1, 2, 4 or 8 bytes reached through it is read and written whole, as an integer of its size: `p*.ctrl.enable = true` reads the register, changes the bit and writes it back (C would touch only the byte, which a register may not allow), so keep one at an address aligned to its size (a register is). A register whose bits change when written as 1 (status flags that clear) says which: `struct.packed.ones_clear(0b110) { enable: bool, done: bool, overrun: bool, _3: u29 }`; writing one field then writes those bits as 0, so `p*.status.done = true` clears that flag and no other set one, and `p*.status.enable = true` clears none. A whole write (`p*.status = .{ ... }`) writes what it is given |
| `[*]T`, `[*mut]T` | many-item pointer, no length: the only pointer with arithmetic (`p + n`, `p - n`, `p - q`) and ordering (`<`, ...) |
| `*align(16) T`, `[*]align(16) T`, `*align(16) []T` | a pointer (or slice) to memory aligned to 16 bytes (more than `T` needs). It converts implicitly to a pointer with less alignment, never to one with more: `(*align(16) T).from(p)` checks it at run time (`incorrect alignment`), as does every `T.from` that makes a pointer needing more alignment than its source guarantees (`(*u32).from(bytes.ptr + 1)`, `(*T).from(address)`); an address known while compiling is checked then (`(*mut u32).from(0x4000_0002)` is an error), so a register block can be a top-level constant. `p + n` keeps the alignment only when `n` items are a multiple of it |
| `[N]T`, `[.]T` | array (by value; `[.]` takes the length from the initializer). A variable, a parameter or a static holds at most 2147483647 bytes: larger data goes on the heap |
| `[]T` | array whose length isn't part of the type: a value only exists at compile time, at run time it lives behind a pointer |
| `*[]T`, `*mut []T` | slice: pointer + length. `*[]u8` is any bytes, `*str` text |
| `Vec(N, T)` | SIMD vector of N items (1 to 256) of an integer of 8 to 64 bits, `f32`, `f64` or `bool` (see [SIMD vectors](#simd-vectors)) |
| `Ended(T, s)` | read-only pointer to items followed by one equal to `s` (C's `const T *` strings and NULL-ended arrays); `c.str` is `Ended(u8, 0)` (see [Sentinels and niche types](#sentinels-and-niche-types)) |
| `NonZero(T)`, `NonMax(T)`, `NonNan(T)` | a number that is never 0, never `T.max`, never NaN: `?NonZero(u32)` is 4 bytes, the missing value being null (see [Sentinels and niche types](#sentinels-and-niche-types)) |
| `?T` | optional; `?*T` is a nullable pointer (same size as `*T`) |
| `(A, B)` | tuple (also as an argument, `List((i32, bool))`, and as a constant, `Pair := (i32, bool);`) |
| `struct { a: T, b: U = default }` | struct; a literal must set every field without a default (a default of `undefined` lets a literal leave the field unset: nothing is written to it, its bytes are `0xAA` in debug and safe builds, and it gives the struct no niche). Like Rust and Zig, its layout isn't fixed: fields may be reordered (today: by alignment, largest first) to save padding. `struct.ordered { }` keeps the declaration order, with C's padding (C's layout), `struct.packed { }` packs bits in declaration order (on every target: Windows too, where C compilers lay out bitfields by Microsoft's rules); a packed field that starts or ends inside a byte shares that byte with another field, so it has no address: taking the address of it, or of anything inside it, is an error (copy it out, use the copy, write it back) |
| `struct.opaque` | a type with no fields, no size and no values, written without braces: only pointers to it (`*T`, `?*mut T`) exist, so it is a handle whose layout belongs to someone else (a C library's `DIR`, a type a module keeps private). Each one is its own type; it can have methods. A variable, field, parameter or result of the type, `p*`, `T.size`, `T{ }`, and arrays, slices or many-item pointers of it are compile errors. In C it is a struct declared and never defined |
| `union { a: T, none: }` | tagged union; `union.raw { }` is a C union; `union.tag(u32) { a: T = 123 }` sets tag values (any compile-time number that fits the tag type; each variant without one has the last one's plus 1, and no two may share one: only `union.open` can name a value twice); `union.open(u8) { a:, b: = 4 }` is every value of its tag type, some named (no payloads): `U.from(n)` takes any `u8`, a `switch` on it needs `else` (unless it names every value of its tag type), and it has no niche |
| `proc(A, B) -> R` | procedure (compile time only, like `type`) |
| `*proc(A, B) -> R` | procedure pointer (a C function pointer), usable at run time |

Values whose size isn't stored in them (`[]T`, `str`, `proc(...)`) are,
like `int` and `type`, compile-time only: a variable of such a type is a
constant, and a parameter of such a type takes its argument at compile
time (as Zig's `comptime` parameters). Their pointers work everywhere.

String literals are values of type `str`. `"hi".len` is known at compile
time. Like an integer literal, a string literal takes the type its place
asks for: `str`, `[]u8`, a byte array (`s: [.]u8 = "hi"`, a `[2]u8`, the
same as `['h', 'i']`) or a `c.str`; with nothing asking, it is a `str`. A
literal that isn't UTF-8 (`"\xff"`) can't be a `str`: it needs a place
that takes bytes (`b: *[]u8 = "\xff"&`), and `x := "\xff"&` is an error
naming the byte. Pointers to literals are written out: `"hi"&` is a
`*str` (it also converts to `[*]u8` and `?*str`), and `"hi" mut&` points
to a writable copy. Compiler-made strings (`T.name`, `f.name`,
`caller_location()`) are `str` values too: `T.name&` is a `*str`. A name
given a string value (`x := "abc";`) is a constant like the literal, so
`x mut&` is a compile error: for bytes to change, declare an array
(`x: [3]u8 = "abc";`).

### Text and bytes

A `str` is bytes that are valid UTF-8; a `[]u8` is any bytes. The
pointers are what code passes around:

- **Text is bytes**: `*str` and `*mut str` convert to `*[]u8`
  implicitly, so text goes wherever bytes are read, and the byte methods
  of `std.mem` (`eq`, `index_of`, `starts_with`, ...) work on it. Indexing
  and slicing are about bytes whatever they point into: `text[i]` is a
  `*u8`, `text[a..b]` a `*[]u8`; `text.part(a, b)` is the same range as
  text, checked to fall between characters (a panic in `debug` and `safe`
  builds). `for` over text gives its bytes; `text.chars()` its
  characters, each a `char`.
- **Bytes are text only through a check**: `(*str).parse(bytes)` returns
  the text or a `Utf8Error`; `(*str).from(bytes)` panics in `debug` and
  `safe` builds when they aren't UTF-8, naming the first bad byte;
  `str.from(bytes)` checks bytes known while compiling. Converting
  without one of them is an error whose notes name them. The forms for
  `*mut str` are the same.
- **Text changes as text**: a `*mut str` converts to `*str`, never to a
  `*mut []u8`, and `text[i]* = x` is an error (it could cut a character
  in two). Its methods keep it UTF-8 (`to_upper_ascii`, `String`'s).
- **On trust**: `(*str).from_unchecked(bytes)` takes bytes as text
  without looking, and `text.bytes_unchecked()` hands out a `*mut str`'s
  bytes to write; the code must keep them UTF-8. Both are on `nox audit`'s
  list (U15 in the safety reference).
- **Where bytes come from**: what the program reads (files, sockets,
  pipes) and what the system names (paths, environment variables, the
  arguments, directory entries, the current directory) are `*[]u8`, since
  a system allows any bytes there; the procedures taking those names take
  `*[]u8` too, so text passes. An array literal mixing text and bytes
  (`[dir, "lib"&]`) is a `[N]*[]u8`.
- **Printing**: an f-string prints text as text and bytes as numbers, like
  any slice (`[104, 105]`); `{bytes#s}` prints bytes as text, with U+FFFD
  for each that isn't UTF-8. Bytes with no specifier warn (in an
  f-string and given to `std.print` and its kin): `{x#s}` for the text,
  `{x#d}` for the numbers. So what an f-string makes is UTF-8 (`allocate`
  and `write_to` give a `*mut str`).

The other literals work the same way (Zig's rule). A literal known whole
at compile time (`[1, 2]&`, `Point{ .x = 1 }&`, `.{ .x = 1 }&` where a
`*Point` is expected, `["lib"&, "../lib"&]&`) is, like a string literal,
read-only memory of the program: its address is valid as long as the
program runs, and it is the same object each time. Its parts may be
numbers, strings, `null`, enum literals, constants, other such literals
and addresses fixed before the program starts (of strings, procedures and
globals); fields it leaves out count with their defaults. Any other
literal (`[x, y]&`, `[1, 2] mut&`) is a temporary of the procedure, kept
until it returns: returning its address is a compile error (see
Lifetimes under Statements).

### Characters

A `char` is one Unicode code point, 0 to 10FFFF without the surrogates
(D800 to DFFF), which are no characters. It takes 4 bytes, and so does a
`?char`: null is a number no character has. What a reader sees as one
character can be several (`é` typed as `e` and an accent, a flag):
`std.unicode.graphemes` walks those.

- **A literal takes the type its place asks for**, as an integer or a
  string literal does: `c: char = 'a'`, `b: u8 = 'a'` (an error for `'€'`,
  whose number is larger), `n: u32 = 'é'`. Beside another value it is
  of that value's type, so `text[0]* == 'a'` compares two `u8`s and
  `b - '0'` is a `u8`. With nothing asking, it is a `char`: `x := 'a'`.
- **A `char` isn't a number.** It compares (`==`, `<` and the rest, by code
  point) with other `char`s and character literals; `switch` takes
  characters and ranges of them (`'a'..='z'`). Arithmetic is an error, on
  `c - '0'` too: the value of a digit is `c.digit_value(10)`, null when `c`
  is none.
- **Conversions are written out.** `u32.from(c)` is its number (`u8.from(c)`
  is checked, as from any larger integer). `char.from(n)` is the
  character with a number: a compile error for a constant that is no
  character's, a panic at run time in debug and safe builds. `char.new(n)`
  gives null instead. An integer never becomes a `char` by itself, and a
  `u8` of some text is a character only when it is ASCII: walk the text's
  characters with `text.chars()`.
- **Printed**, a `char` is the character: `f"{c}"`. `{c#x}` and `{c#d}` are
  its number, `{c#?}` the literal (`'\n'`), which is also how a list or a
  struct shows one.
- A range in a `for` counts, so it is of integers: `for b: u8 in 'a'..='z'`,
  or `for n: u32 in 'α'..='ω'` with `char.from(n)`.

`c.char`, C's, is an 8-bit integer and no relation.

### Zero-sized types

A struct or tuple whose fields are all zero-sized (`struct { }`), and
`()`, take no space. So does a pointer to one (Zig's rule): `*Nothing`
has no bits and doesn't exist at run time, so it never dangles and every
such pointer compares equal. `?*Nothing` has no null value to spare and
is one byte, like `?()`. Having no address, these pointers can't be
converted (`usize.from(p)`, `[*]u8.from(p)`: compile errors) or given to
C (an `extern` signature or a C variadic argument: compile errors; use
`[*]u8` for C's untyped pointers). A `struct.ordered { }` has C's layout
and keeps real pointers, and so do `struct.opaque` (C's opaque types) and
`*[0]T`, which converts to a slice.

### Mutability

- Locals and parameters are mutable (parameters are copies; a large one
  the procedure never writes is passed by pointer, which nothing can tell).
  A local that nothing changes keeps a value known at compile time (see
  "Locals that nothing changes" under Declarations).
- Writing through a pointer requires `*mut`: take one with `x mut&`.
- `x&` gives `*T`; `*mut T` converts to `*T` but not the other way.
- Indexing a `*mut []T` slice gives `*mut T`; a `*[]T` gives `*T`.
- `noalias` before a pointer, many-pointer or slice parameter, a
  modifier like `static` or `extern` (`proc(noalias dst: *mut []u8,
  src: *[]u8)`), promises that during the call no other argument points
  into the memory it points to, so the C compiler can vectorize and keep
  values in registers (C's `restrict`). In `debug` and `safe` builds the
  call checks it and panics on an overlap (`noalias argument 'dst' of 'f'
  overlaps argument 'src'`), unless both arguments are read-only; in
  `fast` and `small` an overlap is undefined behavior. It isn't part of
  the type: `dst` is a plain `*mut []u8`, `f&` a plain `*proc(...)`, and a
  procedure type can't use it.

## Expressions

Precedence from tightest to loosest (`grammar/operators.json`):

```nox
x() x[i] x[a..b] x[&] x[mut&] T{..} .x x.y x* x& x mut& x? x:
[]T [N]T [*]T *T *mut T ?T -x ~x !x compl T try x
x: T
* / %
+ -
<< >>
&
^
|  orelse
== != < > <= >=
x => capture
and
or
x.. ..x x..y ..=x x..=y
a if cond else b
= += -= *= /= %= <<= >>= &= ^= |=
```

As in Zig, `try` is a prefix operator and `orelse` sits with `|`:
`try f() + 1` is `(try f()) + 1`, and `a? orelse 0 == b` is
`(a? orelse 0) == b`. A procedure returning `Result(E, ?T)` is unwrapped
in two steps: `(try f())? orelse d`.

Postfix binds tighter than prefix, so `?u32.size` means `?(u32.size)`;
write `(?u32).size`.

After an operand, `*` and `&` are either postfix (dereference / address
of) or binary (multiply / bit and). The next token decides, and spacing
matters in one case only:

- nothing that starts an operand (`x* = 1`, `x&)`, `p*?`), or `.`, `[`,
  `*`, `&`, `..`: postfix (`p*.x`, `arr&[..]`, `pp**`, `p*..q`);
- `*` followed by `(` or `-`: both readings make sense (`f*(1)` and
  `a*(b + c)`, `p*-1` and `a*-b`), so the type of the left operand
  decides: a pointer is dereferenced, anything else is multiplied. That
  holds for each of several (`a * b * (c) * f*(d)`; past eight in one
  product, at most one more is a call). But
  `p* - 1`, with the `*` against its operand and a space after it, reads
  as a dereference and is one: an error when `p` isn't a pointer (a
  product is `a * -b`);
- anything else is binary: `a*b`, `a&(b | c)`, `x&-x` (`x & (-x)`: an
  address can't be subtracted from).

- **Implicit conversions** (Zig rules) only happen when no value can be
  lost: an integer to an integer of the same signedness with at least as many
  bits, or an unsigned integer to a strictly wider signed one (`u8` to `u16`,
  `u8` to `i16`, but not `usize` to `i32` or `u32` to `i32`); a float to a
  wider float; an integer to a float that holds every value of its type
  exactly (`u24` and `i25` to `f32`, `u53` to `f64`; not `u32` to `f32`); a
  compile-time integer to any type that holds its value exactly
  (`x: f32 = 16777217` is an error); a compile-time float to any float type,
  rounded to it (`x: f32 = 0.1`), and to an integer type when it has no
  fraction (`2.0`). A float never converts to an integer
  implicitly.
- **Arithmetic** needs a common type. Untyped literals adapt to the other
  operand, and integers of different types are widened to the type the other
  one converts to (`u8 + u16` is `u16`; `u32 + i32` is an error). An
  operand with a type keeps it even when its value is known: with
  `a: i8 = 64; b: u8 = 64;`, `a + b` and `b + a` are both an error, so
  neither the order nor the values decide the type. An
  integer meets a float when it converts to it (`u8 + f32` is an `f32`;
  `i64 + f64` is an error). `-x` on an unsigned integer is an error.
- **Integer overflow is an error**: at compile time it doesn't compile, at
  run time it panics (`integer overflow`), for `+ - *`, `/` (`MIN / -1`),
  unary `-` and compound assignments, including odd widths (a `u3` never
  holds 8). Division by zero panics. Shifts follow Rust: the shift amount
  must be smaller than the bit width (`shift amount too large`), and bits
  shifted out by `<<` are lost. There are no wrapping operators: wrapping
  and saturating arithmetic are procedures in a namespace per mode on every
  integer type: `i32.wrapping.add(a, b)` (`add sub mul neg`, modulo
  2^bits) and `u8.saturating.sub(a, b)` (`add sub mul shl`, clamped to the
  type's range), at compile time too. They read best with `using`:
  `using i32.wrapping; h = add(mul(h, 31), c);`.
- **Floats** follow IEEE 754, round to nearest: each operation is rounded
  to its type on its own, at run time as while compiling, so a program
  computes the same floats on every processor. A multiply is never fused
  with an add (the C backend passes `-ffp-contract=off`; the native
  backend never fuses), and 32-bit x86 computes with SSE2, not in the
  x87's wider registers. Division by zero gives an infinity or NaN, not a
  panic. std's float functions (`std.math`) are Nox code on these
  operations, so they give the same bits everywhere too.
- **Checked arithmetic**: `T.checked` is a third such namespace
  (`add sub mul neg`), returning an optional: `i32.checked.mul(a, b)` is
  null when the product doesn't fit, so `i32.checked.add(a, b)? orelse
  return .overflow` handles overflow without panicking.
- **Order of evaluation**: left to right. A call evaluates the procedure
  it calls, then its arguments in the order written (`f(a(), b())` calls
  `a` first); so do the two operands of an operator, an index after what
  it indexes, the items of a literal (as written, not in field order) and
  the values of an f-string. An assignment finds its place before it
  computes its value, and `x += f()` reads `x` before calling `f`. A
  run-time check is part of this order: of `a[i] + b[j]`, the first index
  out of bounds is the one that panics. (`and`, `or`, `orelse` and
  `a if c else b` evaluate a side only when it's needed.) C leaves most of
  this open; the C backend keeps the order with temporaries.
- **Explicit conversions** (as Zig): `T.from(x)` converts
  between numbers, panicking if the value doesn't fit in an integer type
  (floats truncate toward zero first); `T.truncate(x)` keeps the low bits
  of an integer. `T.from` also converts between pointers and between
  pointers and `usize`, with two limits. It never makes a read-only
  pointer writable: `(*mut T).unconst(p)` does, from a `*T` (or `[*]T`,
  `*[]T`, or an optional one) and nothing else, and writing through the
  result is undefined behaviour if the memory really is read-only (a
  string literal, a constant). And between pointers to two different
  types, it never makes a pointer to a type with invalid bit patterns (a
  niche, see Layout: `bool`, odd-width integers, tagged unions,
  optionals, anything holding a pointer), except from untyped bytes
  (`[*]u8`, `*[]u8`, `*u8`: allocators and C hand out memory that way) and
  between a `struct.ordered` and its first field, which share an address:
  `(*bool).from(x&)` with `x: u32` is an error, `(*bool).from(bytes.ptr)`
  is not. A float converted at compile time is rounded to its
  type, as at run time.
- **Bit casts**: `T.bitcast(x)` keeps the bits and changes the type
  (`u32.bitcast(f32.from(1.0)) == 0x3f800000`, `i8.bitcast(u8.from(255))`
  is `-1`). Both types need the same size in bits and a fixed memory
  layout: numbers, `bool`, `struct.packed`, `struct.ordered`, `union.raw`, and
  arrays and vectors of those; never pointers (use `T.from`), plain structs, tagged
  unions or optionals. The bytes are those in memory, so a packed struct
  of `u8`s reads an integer in the target's byte order. Known values are
  cast at compile time.
- **Members** are reached on values only: through a pointer `p` write
  `p*.x`, `p*.0`, `p*.variant`. The exceptions are a slice's own
  properties, `s.len` and `s.ptr`. `.len` is defined on arrays and slices
  (a pointer to an array needs `ap*.len`).
- **Indexing**: `array[i]` is the element. `slice[i]`, `ptr_to_array[i]` and
  `many_ptr[i]` give a **pointer** to the element, so you write `s[i]*`
  (or `ap*[i]` for the element of a pointed-to array). Bounds are checked
  (except many-item pointers). So `s[i] == t[j]` compares two addresses,
  which warns: `s[i]* == t[j]*` compares the elements, and addresses
  compared on purpose are written `s[i]& == t[j]&` (or held in a variable).
- **Slicing**: `x[a..b]`, `x[a..]`, `x[..b]`, `x[..=b]`, `x[..]`. On an
  array value it is that part of the array itself, so as a value it is a
  copy (a `[b - a]T` when the bounds are known at compile time); its
  address is a slice: `arr[a..b]&` or `arr&[a..b]` (`mut&` for a writable
  one). On a slice or a pointer to an array it gives a slice directly.
  Assigning to a range copies: `dst[0..n] = src;`. So does assigning
  through a slice, `dst* = src*;`, which is `dst[..] = src;` (`dst = src;`
  makes `dst` point to other items). Both sides must have the same length.
- **Iterating**: `for x: in array` gives the elements; `for p: in slice`
  (or a pointer to an array) gives pointers to them, which is how a loop
  works by reference.
- **Optionals**: `x?` unwraps (panics on null). `x == null` tests.
  `x? orelse d` / `x? orelse return e` supply a default. Where `x` has an
  address, `x?` is the value inside it, not a copy: `x? mut&` is a pointer
  to it, `x?.n = 7`, `x?[i] = v` and `x? += 1` change it, and
  `x? mut&.method()` works on it, as `u.name` does for a union's payload.
  It changes where `x` may: not through a `*?T`. `y := x?` copies, as any
  declaration does. A pointer to the value is good only as long as the
  value is there: once `x` is null, what it points to means nothing, and
  using it is an error where the compiler can tell, as for a union that
  became another variant:

  ```nox
  s := stage? mut&;
  stage = null;
  s*.score += 1;               // error: 's' points to a value 'stage' no longer has

  if shape.circle mut& => c: {
      shape = .{ .rect = r };
      c* = 2.0;                // error: 'shape' became '.rect'
  }
  ```

  After a new value (`stage = Stage{ };`) the pointer leads to that one.
  The compiler follows both within one procedure, and says nothing once
  `x` was tested or handed on (`x mut&`) since.
- **Equality**: `==` / `!=` compare numbers, bools, pointers (addresses),
  optionals, and structs, arrays, tuples and unions of one type member by
  member (`c := [1, 2]` takes the other side's item type). An optional
  compares with a value on either side (`q == p`, `p == q`): the value
  converts to the optional's type, and null equals no value. Slices, and
  values containing them (optionals of them too), can't be compared: use
  `a.eq(b)`.
- **Unions**: `u.name` reads the payload (panics if another variant is
  active); `u.name = v` switches the active variant. `u == .name` tests the
  tag. `U.tag_of(u)` is the raw tag (an integer of `U.tag_type`;
  `U.tag_of(.eof)` is known at compile time). A `union.open(T)` also holds the values of
  `T` it doesn't name: `U.from(n)` makes one from any `T` (a named one
  known at compile time is that variant), and a `switch` on it needs an
  `else` prong, unless the union names every value of its unsigned tag
  type (`union.open(u2) { stay:, move:, cell:, split: }`): then a prong
  for each variant is enough. Values convert into a union implicitly
  whenever the variant can be inferred: when exactly one variant takes
  their type (`ok` wins ties), so `return 0;` in a procedure returning
  `Result(E, i32)` is `.ok(0)`. `.name` converts to a payload-less
  variant, also one of a payload union: `return .out_of_memory;` in a
  procedure returning `Result(AllocError, T)` is an `err`, and
  `.{ .syntax = msg }` works the same way for variants with a payload
  (also into an optional payload: `return .nan;` into `Result(E, ?Float)`).
  Literals follow the same rule: `(1, 2)` or `.{ .radius = 2.0 }` converts
  into the only variant whose payload it fits (two that fit is an error
  naming them). Variants are reached through values and literals, never
  through the type: `Level.mid` and `Shape.circle{ 2.0 }` are errors,
  written `x: Level = .mid` (or `.mid` wherever the type is known) and
  `Shape{ .circle = .{ 2.0 } }`. A variant without payload can also be
  named alone in a literal, `Level{ .mid }` (`.{ .mid }` with a known
  type), the same as `Level{ .mid = () }`. So, like struct fields, variants can
  have any name but `type`: `size`, `kind`, `name` and `tag` included.
- **`=>` is the right-assignment operator.** `e => target` does two things:
  it assigns the value of `e` to `target` (declared there with `:`, as in
  `=> v:`, or an existing variable, `=> v`), when `e` gives one; and it is
  a `bool` expression saying whether it did. `e` is an expression that may
  fail to give a value, the same ones `orelse` takes: `x?`, `u.variant`,
  `r.ok`, `a[i]`; a whole optional or `Result` is an error. So
  `if x? => v: { }` runs its body when `x` holds a value, `while
  it.next()? => v: { }` loops as long as it binds, and outside a condition
  `hit := s.square => _;` is just the `bool`. A declaring `=>` can also be
  a term of an `and` chain in an `if` or `while` condition:
  `if ready and x? => v: and v > 0 { }`; the name is visible in the terms
  after it and in the body, never in `else` (and never under `or` or `!`).
  In a `switch` the pattern
  selects the variant, and `.circle => r: do { }` assigns its payload to
  `r`, which always succeeds in that prong.
  Add `mut&` before `=>` to bind a pointer: `if c.ok mut& => p: { p* = 9; }`.
  A plain name instead of `v:` assigns to an existing variable. A tuple,
  array or struct value can be taken apart as it's bound, as in a
  destructuring assignment: `.pair => (a:, b:) do { }`,
  `if p.pair => (x:, _) { }`. The target is only that: a name (`v`, `v:`,
  `v: T`) or a tuple of them, so `x? => q: q.len > 0` is an error (with a
  test, write `x? => q: and q.len > 0` in a condition).
- **`orelse`** falls back when the expression on its left can't give a
  value, the same way for every such expression: `x?` (null), `u.variant`
  (another variant is active), `r.ok` (an error) and `array[i]` (out of
  bounds). The right side runs only then; it is a value of the same type
  or something that leaves (`return`, `break`, `continue`, a panic).
  `orelse` doesn't apply to a whole optional or `Result`: write `x?` or
  `r.ok`.
- **`try x`**: if `x` is a union with an `ok` variant and another variant is
  active, return it from the current procedure. Variants are matched by name
  when the procedure returns a different union type. Like Rust's `From`,
  an error converts into the procedure's error type when that is a union
  with exactly one variant holding it: `try a.alloc(u8, n)` in a procedure
  returning `Result(ParseError, T)`, with
  `ParseError := union { alloc: AllocError, ... }`, returns
  `.{ .alloc = e }`. An error union whose variants all exist in the
  procedure's error type, with the same payload types, converts variant by
  variant (`{ read: ReadError, alloc: AllocError }` into a union that also
  has `read` and `alloc`). Failing both, it goes deeper: into the one
  variant whose own union takes the error by these rules (a
  `ParseIntError` into `ConfigError := union { std: Error, ... }` becomes
  `.{ .std = .{ .parse_int = e } }`); two such variants are a compile
  error. No procedure is ever called. `try` applies to Results only, as in Zig; an
  optional's absence is passed on with `x? orelse return null`.
- **Literals**: `T{ a, b }` / `T{ .a = 1 }` / `.{ ... }` (type from context),
  arrays `[1, 2]`, tuples `(1, "x")`. Missing struct fields take their
  default (known while compiling, see Procedures); a missing field without a default is an error (as in Zig).
  `.{ .n = 1, .s = "x"& }` without context makes an anonymous struct.
- `[x].repeat(n)` and `a.cat(b)` build arrays (and strings) of a length
  known at compile time. The items are evaluated once, then copied:
  `[next()].repeat(4)` calls `next` once.
- `x.type` is the type of an expression, also where the type of a local is
  written (`last: items.type = [6, 7];`); its properties are listed under
  Reflection below.

## Statements

- `if cond { } else if c { } else { }`. Conditions known at compile time
  only compile the taken branch. So does a condition that a known operand
  decides: `x and <false>` is false and `x or <true>` true, so in
  `if !found and f.value_type == bool { }` (in a `for f: in T.fields`) the
  body is compiled only for bool fields. The run-time part (`!found`)
  still runs, so its effects happen as they would at run time.
- `while cond { }`. `break` and `continue` target the innermost loop, or a
  label: `@outer while ... { break @outer; }`.
- `for x: in items, i: in 0.. { }` iterates several sequences in lockstep and
  stops at the shortest. It never calls a procedure, so what has a `next`
  is gone over with `while`: `with it := text.tokenize() while it
  mut&.next()? => word: { }`. Arrays yield values, `arr mut&` and slices yield
  pointers, ranges yield integers (`usize` unless typed: `for i: u8 in 0..10`).
  A typed capture over an array literal types its items (`for n: usize in
  [0, 2, 100]`); over anything else it must be the items' own type.
  A range in a `for` always gives its start: `for i: in ..n` is an error
  (write `0..n`). `by step` sets a stride, an integer known at compile time
  and not 0, on anything a `for` goes over: `xs by 3` visits the first item
  and every third after it. A negative step goes backwards from the end:
  `xs by -1` visits the last item down to the first, `xs by -3` the last and
  every third before it, whether `xs` is an array, a slice, a string or a
  range (`for i: in 0..n by -1` is n - 1 down to 0). Each sequence of a loop
  has its own step, and `i: in 0..` beside `x: in xs by -1` still counts the
  passes up from 0 (`i: in 0..xs.len by -1` gives the items' indexes). A
  range going down starts at its high bound, and the low one may be left
  out: `..n by -1` counts down from n - 1 without an end, like `0..` counts
  up, and `n.. by -1` is an error. An open range only goes beside a
  sequence that ends the loop. `for _ in` ignores the item.
  A range's bounds are evaluated in the order they are written, counting
  down too. A loop runs as many times as its shortest sequence says,
  however many that is (`0..=u64.max` is 2^64 items). An open range ends
  at its type's last value (its first, counting down): when a pass needs a
  value past it, a checked build panics (`open range ran past the last
  'u8' value`) and a build without checks ends the loop there; a loop that
  another sequence ends first is fine (`for x: u8 in 254.., y: in [a, b]`).
  An array is read where it is, each item when its pass starts, so a write
  to a later item during the loop is seen (loop over a copy, `b := a;`,
  for the items as they were); an array a call gives is made once. All of
  this holds while compiling too: a constant a loop computes is what the
  program would compute.
  `for (a:, b:) in pairs` takes each item apart as `(a:, b:) = item` would
  (a slice's pointer items: what they point to, copied), with the same
  rules as a destructuring declaration; not over `mut&` (the parts are
  copies), and not over a compile-time list (`T.fields`).
  Without its `:`, a capture assigns an existing variable instead of
  declaring one (`for i in 0..n` sets `i` on each pass), so after the loop
  `i` holds the last value assigned, or is unchanged if there was none.
- `switch` doesn't apply to optionals: test one with `if x? => v: { }`.
- `switch x { 1, 2 do { } 5..=9 => v: do { } else { } }`. Every prong
  body is introduced by `do` (the role of `=>` in other languages), except
  the `else` prong. Prongs follow each other with nothing in between, like
  `if c { } else { }`; the standard layout puts one per line. Unions must be covered exhaustively (or have `else`);
  other types need `else` unless every value is covered. Switching on `*str`
  compares contents. `.v mut& => p: do { }` captures a pointer to the
  payload.
- Labeled switch: `@sw switch x { 1 do { continue @sw 2; } ... }`
  re-dispatches with a new value; `break @sw` leaves it.
- `defer stmt;` runs when the enclosing block exits (in reverse order),
  including via `return`, `break`, `continue` and `try`. A labeled defer
  `@failure defer cleanup();` can be cancelled with `break @failure;`.
  Several defers may share a label (`@failed defer a.free(x);` after each
  allocation): one `break @failed;` cancels every defer of that label met
  so far.
  `return`, `break` and `try` are not allowed inside a defer: handle a
  result there (`if f().err => e: { ... }`, or `_ = f();` to drop it).
  `break @failed;` goes on with the next statement, so it can't stand for a
  value (`x? orelse break @failed` is an error).
- Labeled blocks: `@name { ... break @name; ... }`.
- `with` has two meanings. `with T: type { ... }` declares generics (see
  below). `with x := v, ... { ... }` opens a block whose variables live only
  inside it, and it can prefix a statement:
  `with i := 0 while i < 10 { defer i += 1; }`.
- `using expr;` makes the members of a namespace, module or type visible
  until the end of the block: `using std.math; y := cos(x);`,
  `using i32.wrapping; h := add(a, b);`. As a `with` item it covers one
  block and nothing leaks out of it:
  `with using std.math { d = sqrt(x * x + y * y); }` (procedure bodies
  only; at declaration level `using` covers the file).
- `using` on a struct field (`struct { id: u64, using position: Vec3 }`)
  makes the field's own fields reachable from the struct: `e.y` is
  `e.position.y`. On a `union.raw` field it makes the union's members
  reachable (C's anonymous union: two registers at one address). A field
  of a `union.raw` can have it too, as C's unnamed structs inside unions
  do: `Large := union.raw { using parts: Parts, all: i64 };` gives
  `large.low` for `large.parts.low`. Not a variant of a tagged union.
- `return value;` Nothing is ever returned implicitly: a procedure with a
  return type (`-> T`) must end every path with `return value;`, including
  `return .ok;` for `Result(Error)` and `return null;` for an optional.
  Reaching its end is a compile error, and so is a bare `return;`. Only a
  procedure without a return type may end without one, or use `return;`.
  A path counts as ended after `return`, a call that never returns
  (`std.panic`), `break`/`continue`, or a `while true` loop with no `break`.
- **Lifetimes, only what is certain.** These are compile errors; anything
  the compiler can't prove wrong compiles:
  - returning the address of a local variable or a parameter (`return x&;`,
    `return a&[0..2];`, `return .{ .p = x& };`), also through a local that
    holds it and is never reassigned (`q := x&; return q;`): that memory
    is gone once the procedure returns. A zero-sized value
    (`struct { }`, `()`) is the exception: a pointer to it has no bits
    (see Zero-sized types), so it can't dangle
    (`return Format.from(Usage(T){ }&, Usage(T).write&);`);
  - returning the address of a temporary value (`return compute()&;`):
    `&` of a value that isn't a place keeps it in a temporary of the
    procedure. So is a literal holding values known only at run time, or
    taken with `mut&` (`return [x, y]&;`, `return [0, 0] mut&;`); one
    known whole at compile time is static (`return [1, 2]&;` is fine, see
    Types);
  - storing a local's address in a global or a `static` (`keep = x&;`),
    which outlives it, or through a pointer parameter (`h*.next = x&;`)
    when nothing that can run after the store mentions `h` again (a later
    statement, the loop around it, a `defer`): the caller's memory would
    keep it;
  - the same through a call, one step: a procedure whose every `return`
    gives one of its pointer parameters, a part of what it points to
    (`p[1..]`, `p[i]`, `p*.f&`) or `null`, and never assigns them, returns
    memory of its argument, so `return first(x&[..]);` and
    `h*.next = id(x&);` are errors too (when every argument it may return
    from is a local's address). No annotations: the compiler reads the
    procedure's returns;
  - using a pointer into a container (`p := m&.get_ptr(k)?;`,
    `p := list.elems;`) after a call on the same container that takes an
    allocator and so may move its memory (`m mut&.put(a, k, v)`), anywhere
    later in the procedure on a path through that call (after an `if`
    whose branch made it, after a loop whose body did; not in the other
    branch): get the pointer again after it. However it was unwrapped
    (`orelse return`, `if m&.get_ptr(k)? => p:`), through copies
    (`q := p;`), items and slices of it, an iterator, and the pointers in
    what a call returns (`r := try m mut&.get_or_put(a, k)`: `r.value`,
    but not `r.found_existing`). The container is a local, a field of one,
    or what a pointer leads to (`m: *mut HashMap(K, V)`, `this*.items`);
  - making a container grow while a loop goes over it, when there may be a
    next turn (`for x: in list.elems { try list mut&.append(a, x*); }`,
    `while it mut&.next()? => e: { try m mut&.put(a, k, v); }`): go over
    the places (`for i: in 0..list.elems.len`), or do it after the loop. A
    `break` or a `return` after the call is fine;
  - using a pointer to a block's local after the block ended
    (`if c { y := 3; p = y&; } print(p*);`), as long as it wasn't
    reassigned;
  - starting a thread whose arguments hold the address of a local
    (`t := try Thread.spawn(a, f, (x mut&,));`) without calling `t.join()`
    later in the procedure, dropping the `Thread`, or detaching it: the
    local is gone once the procedure returns;
  - returning memory that a `defer` frees (`defer list mut&.drop(a);`,
    then `return list.elems;`, `return list;` or `return m&.get_ptr(k);`;
    `defer a.free(s); return s[1..];`): the value is made before the
    `defer` runs, so the caller would get a pointer to freed memory. A
    labeled `defer` may be cancelled, so it doesn't count: free on failure
    only (`@failure defer list mut&.drop(a);`, and `break @failure;`
    before the `return`), or return a copy;
  - using a copy of a pointer after its memory was freed
    (`s := list.elems; list mut&.drop(a); print(s[0]*);`,
    `q := p; a.destroy(p); print(q*);`), also when a `defer` freed it as
    its block ended. The compiler reads which fields a `drop` frees (its
    `a.free(this*.elems)`, and the `drop`s it calls on fields), if it ends
    with `this* = undefined;`, and leaves out what it frees only sometimes
    (when the last owner goes). It follows locals (`t := s;`), not pointers
    kept in arrays, structs or behind other pointers, and lets go when the
    variable copied from may have changed since (assigned, or handed out
    with `mut&`);
  - using a local handed to a thread as `*mut`
    (`t := try Thread.spawn(a, f, (x mut&,));`) before `t.join()` on some
    path: reading or writing `x`, taking its address, or handing it to
    another thread would race with the thread. `x.len` and `x.type` are
    fine. A `defer t.join();` gives `x` back when its block ends, and a
    `defer` written after it can't use `x` (it runs first). Locals whose
    type holds a `std.thread.Mutex` or `Condition`, or an
    `std.atomic.SpinLock` or `Value`, are exempt: they are made to be
    shared. A local handed out read-only (`x&`) is not covered.
- A procedure whose return type exists only at compile time (`proc(...)`,
  `type`, `str`) runs at compile time, so its arguments must be known
  there: `pick(true)(7)` calls the procedure `pick` returns.

## Procedures

```nox
add := proc(a: i32, b: i32 = 1) -> i32 { return a + b; };
```

- Parameters may have default values. `proc(...) { }` returns nothing.
- **A default is known while compiling**, a parameter's and a field's: the
  value itself, or what a procedure gives that the compiler runs, as for a
  constant (`empty: *[]u8 = std.mem.empty(u8)`, `root: f64 =
  std.math.sqrt(2.0)`). Leaving a default out shows nothing, so nothing
  may happen there: one that would call a procedure in the running program
  (`id: u32 = next_id()`), or read a `static`, is an error where it is
  written. The address of a `static` is fine, and so is
  `builtin.caller_location()`, which is known for each call.
- Every number type has its operators as methods (`lib/builtin.nox`),
  named as in `T.supports`: `add`, `sub`, `mul`, `div`, `rem`, `neg`,
  `bit_and`, `bit_or`, `bit_xor`, `bit_not`, `shl`, `shr` (by a `u32`),
  `eq`, and `order`, which returns a `builtin.Order` (`.less`, `.equal`,
  `.greater`). A type has a method when it supports the operator (`u8` has
  no `neg`). `bool` has no such methods (`and`/`or` are keywords and
  nothing needs them). Wrapping and saturating arithmetic are in the
  namespaces `T.wrapping` and `T.saturating` (see Expressions).
- A generic declaration attached to a bare parameter,
  `with T: type { T.m := ...; guard; }`, exists only for the types that
  pass its guards (see Guards); on a pattern such as `List(T)`, a failing
  guard is an error at the call.
- Methods are ordinary procedures attached to a type. `x.method(args)`
  passes `x` as the first argument, exactly as it is: taking an address
  or dereferencing is written out. A method taking `*Self` is called as
  `x&.method()`, one taking `*mut Self` as `x mut&.method()`, and one
  taking `Self` through a pointer `p` as `p*.method()`. Otherwise the
  receiver converts like any argument (`*mut T` to `*T`, `T` to `?T`, the
  address of an array to a slice: `names&.join(a, ", "&)`). A
  declaration whose first parameter doesn't take the receiver
  (`Point.new := proc(x: f32, y: f32) -> Self`) is called on the type,
  `Point.new(1.0, 2.0)`; `p.new(2.0)` is an error.
- Naming convention (style, not enforced): the first parameter is `self`
  when it is the value (`self: Self`) and `this` when it is a pointer
  (`this: *Self`, `this: *mut Self`), so a body shows which one it has:
  `self.x` reads a copy, `this*.x` goes through the pointer.
- A method names its own type `Self`, everywhere: parameters, return
  type and body (`Point.moved := proc(self: Self) -> Self { return
  Self{ ... }; }`). Writing the name of a struct or union declared in the
  same file inside one of its methods is a warning (inside a nested
  `struct { }` or `union { }`, `Self` is that type, so it isn't checked).
- Procedures exist at compile time: `f: proc(i8) -> i8 = add;` is a
  constant, and a `proc(...)` parameter is a compile-time parameter.
  `add&` is a `*proc(i8) -> i8`, a value that can be stored, passed and
  chosen at run time; a call through it is always `f*(x)`, never `f(x)`.
  A generic procedure has one address per instance, so its address needs
  the pointer's type: `id: *proc(i32) -> i32 = same&;`.
- A procedure literal can leave out parameter and return types when it is
  passed or declared where a procedure type is expected:
  `list.sort(proc(a:, b:) -> { return .less; })`,
  `half: proc(i32) -> i32 = proc(x:) -> { return x / 2; };`.
- A procedure written inside another may use its local variables (a
  closure), by reference, and only while that procedure runs: it can be
  called there, or passed to a procedure parameter (a compile-time
  parameter, so the callee is compiled for it) and called or passed on by
  the callee. It has no address (`f&` is an error), so it can't be stored,
  returned, or given to a thread, and a procedure with `noalias`
  parameters can't take one. A closure that changes a local can't be
  given in a call that also passes that local by pointer (`x mut&`,
  `x&[..]`, `x.f&`): the callee could be using the pointer while the
  closure changes or moves it (exclusivity, as in Swift; reads are free).
  `return` and `try` inside it leave the closure. Nothing is allocated: the addresses of the locals it uses go
  in a struct on the stack, passed to it as a hidden argument. Its
  assignments don't count for initialization in the enclosing procedure
  (`x: u8; each(1, proc(i: i32) { x = 1; }); _ = x;` is an error).
  Procedures may use globals, constants and types from any enclosing scope.
- `.callconv(.C)` / `.callconv(.winapi)` set the calling convention, and
  `proc.inline(...)` makes a procedure always inlined (C's `always_inline`;
  a recursive one fails to compile), `proc.noinline(...)` never inlined
  (C's `noinline`); a procedure has at most one of the two. Modifiers combine:
  `proc.inline.callconv(.C)(x: i32) -> i32 { ... }`. `proc.suspending(...)`
  is an import of a program for wasm32-freestanding that may wait for its
  host's promise (`extern "net" fetch_text: proc.suspending(url: *str) ->
  js.Object;`, tooling.md, "JavaScript glue").
- `extern name: proc(...) -> R;` declares a C function using Nox types
  (untyped memory is passed as `[*]u8` / `[*mut]u8`, C's types are in
  `import("c")`: `c.int`, `c.long`, ...). When the program also imports a
  C header that declares `name`, the two must agree, or it is an error:
  the number of parameters, `..`, and for each parameter and the return
  its kind (integer, float, pointer, aggregate), size and pointer depth.
  A `void` return may drop C's result; signedness and `const` aren't
  compared. The header is the one of the target being built, so a
  declaration shared by several targets is checked once per target.
- **Variadic C functions** end their parameters with `..`:
  `extern printf: proc(format: [*]u8, ..) -> c.int;`. Only `extern`
  declarations (and `*proc` types) can: Nox procedures are never variadic.
  The extra arguments get C's promotions (small integers to `int`, `f32` to
  `double`; untyped numbers are `i32` and `f64`), and only numbers, bools
  and pointers are accepted: a `*str` is refused (pass `"text\x00"&.ptr`).
  Calls of C's printf and scanf families (`printf`, `snprintf`,
  `sscanf`, `quadmath_snprintf`, ...) whose format is written at the call
  are checked against it, as `-Wformat` does: the number of arguments, and
  that each is what its conversion reads (`%d` an integer of at most 32
  bits, `%lld` 64, `%f` an `f32` or `f64`, `%Lf` a `c.longdouble`, `%Qf`
  an `f128`, `%s` and `%p` pointers).
- **Exporting:** `extern name := proc(...) -> R { ... };` at the top level
  defines a C function named `name`, for C (or anything linking with C) to
  call; it is compiled even if Nox never calls it. It takes no compile-time
  parameters, and its name must be a C identifier not starting with `nox_`
  or `f_`. In a `namespace { }` it is an error, and so are two of one name
  in a program: C has one of each. `nox build --lib` (a static library) or `--shared` (`.so`,
  `.dll`, `.dylib`) builds a file's exported procedures without a `main`;
  no code runs when the library is loaded. Other code can name only those
  procedures, so one program can have several Nox libraries.
- **WebAssembly without WASI** (`--target wasm32-freestanding`, a module
  for a page or any other host): `extern "env" f: proc(...) -> R;`
  imports `f` from the host's module `env` (the string names the import's
  module, as in Zig; only procedures can be imported), and an exported
  procedure is an export of the module, beside `memory` and `main`, which
  runs the program and returns its exit code (tooling.md, "WebAssembly").
  Under WASI (`wasm32-wasi`) the host's modules are those named `wasi_...`:
  `extern "wasi_snapshot_preview1" sched_yield: proc() -> c.int;`.
- **C strings:** `c.str` is `Ended(u8, 0)`, C's `const char *`, one
  pointer (`?c.str` is a nullable `char *`): `extern getenv: proc(name:
  c.str) -> ?c.str;`. A string literal converts to it where one is
  expected (`getenv("HOME")`), and that literal is stored with a 0 after
  it (one with a 0 inside is an error). A literal written where a
  read-only `[*]u8` is expected converts too, also stored with a 0 after
  it: a C header's `const char *` field or parameter (`?[*]u8`) takes
  `.pName = "main"`. A pointer to a literal (`"text"&`) promises no 0
  after its bytes: a `[*]u8` for C from one is `"text\x00"&.ptr`. See
  [Sentinels and niche types](#sentinels-and-niche-types).
- C's types are distinct types (like Zig's `c_int`), with the size of the
  C type on the target. Implicit conversions use what C *guarantees* on
  every target, so code that compiles here compiles everywhere: `i16` and
  `u8` convert to `c.int` (at least 16 bits), `c.int` converts to `i32` and
  `i64` (at most 32 bits here), but `i32` to `c.int` needs `c.int.from(x)`,
  and `c.char` (signed or not depending on the target) only converts to
  wider signed types. `c.bool` is `bool`; `c.float`/`c.double` are `f32`/`f64`.

## Compile time and generics

- Types are values of type `type`. A procedure that returns `type` is run at
  compile time. Its results are memoized, so `List(i32) == List(i32)`.
- `ret: type; ret.Node := ...; ret = struct { ... };` declares a type before
  defining it. That lets nested types refer to each other.
- Parameters of type `type`, or marked `compl T`, are compile-time
  parameters: every distinct argument creates a separate copy of the
  procedure (`proc(e: compl Endian)` called with `.big`). The argument is
  checked against `T` like any other: `300` for a `compl u8` is an error at
  the call. A float is rounded to `T` first, so `2` and `2.0` for a
  `compl f64` make one copy. Such a parameter may have a default
  (`n: compl usize = 4`, `T: type = i32`).
- Copies that ask for copies without end are an error: at most 1000 copies
  may be waiting for one another, and compile-time calls nest at most 100
  deep.
- `with T: type, N: usize { ... }` declares generic declarations:
  - `name := proc(x: T) -> T { ... }` infers `T` from the arguments
    (untyped literals default to `i32`/`f64`). A procedure whose
    parameters and result never name `T` is an error: no call could
    decide it. To pass a type, take it as a parameter,
    `count := proc(T: type) -> usize`, called as `count(Shape)`.
  - `List(T).method := proc(self: Self) ...` adds methods to every type
    made by `List`, matching `T` against the receiver's type.
  - A type function that only gives a type others make too is seen
    through: with `Matrix := proc(T: type) -> type { return Array(T, 2) };`,
    a parameter `m: Matrix(T)` takes an `Array(f64, 2)` and infers
    `T = f64`.
  - The `require(...)` calls inside a generic block are its **guards**,
    checked at compile time for every instance before anything is built
    (see Guards). Any other expression there does nothing, and a warning
    says so (`T.kind == .int;` was probably meant as
    `require(T.kind == .int);`).
- **Reflection.** `x.type` is the type of any expression (a procedure's is
  its procedure type): the type the compiler has for it, so a compile-time
  integer (a literal, a constant) is an `int`, while a variable has the
  type inferred for it from its uses (`i32` when nothing decides, as in
  Rust); a float literal gives `compl f128`, the type of compile-time
  floats (exact while folded, at `f128`'s precision; `compl f128` written
  as a type means it too). Values of type `type` have these properties, all
  known at compile time:

  | Property | Of | Value |
  |---|---|---|
  | `name`, `size`, `align`, `kind`, `type` | every type | a `str` value (`T.name&` is a `*str`), sizes, an enum literal (below), `type` |
  | `bits`, `signed` | integers, floats | `u16.bits == 16`; floats are signed |
  | `min`, `max` | integers | the range |
  | `inf`, `nan` | floats | |
  | `child` | pointers, slices, optionals, arrays | the element type |
  | `mutable` | pointers | whether it is `*mut` / `[*mut]` |
  | `len` | arrays, tuples | the length |
  | `fields` | structs, tuples | a `[N]builtin.Field` |
  | `variants` | unions | a `[N]builtin.Variant` |
  | `tag_type` | tagged unions | the tag's integer type |
  | `decls` | every type | a `[N]builtin.Decl`: the declarations attached to it, generic methods included |
  | `params`, `return_type` | procedures | a list of parameter types, the return type |

  `builtin.Field`, `builtin.Variant` and `builtin.Decl` are
  compile-time-only structs:

  ```nox
  Field := struct { name: str, value_type: type, index: int, has_default: bool, offset: int };
  Variant := struct { name: str, value_type: type, index: int, tag: int };
  Decl := struct { name: str, value_type: type, index: int };
  ```

  A declaration's `value_type` is the type of its value: a method's is its
  procedure type (`i32.decls` includes `add: proc(i32, i32) -> i32`), a
  nested type's is `type`. `d.get(x&)(...)` calls the method on `x`.

  so `f.type` is `builtin.Field` (like any value, `.type` is its own type)
  and `f.value_type` is the type the field holds (`()` for a variant
  without payload). `f.get(x)` reads that field (or variant payload,
  checked like `u.name`) of `x`, and `f.set(x mut&, v)` sets it (a
  variant: makes it the active one); `f.default` is a field's default
  value (when `f.has_default`). `f.offset` is where the field starts in
  its struct or tuple, in bytes (C's `offsetof`; a plain struct's fields
  may be reordered, and the offset says where each went); a field of a
  `struct.packed` that starts inside a byte has none (a compile error).
  Lists of them (and `params`, `decls`)
  are compile-time arrays: they have `len` and can be indexed with a
  compile-time index (`T.fields[0]`). A `for` over one is unrolled (like
  Zig's `inline for`): the body is compiled once per item, with the
  capture a compile-time constant, so `f.get(x)` and
  `if f.value_type == i32` are resolved for each item. Ranges beside it
  give an index, a compile-time integer too (`for v: in T.variants, i: in
  0.. { }`; the shorter one ends the loop, as in any `for`); other
  run-time lists can't go beside it. `by` works on the list and on the
  ranges, as in any `for` (`T.fields by -1`: the last field first).
- `x.type` always means the type of `x`, so a plain `type` can't name
  anything after a dot: struct fields, union variants, field names in
  literals and declarations attached to types (`T.type := ...`) are
  errors. A quoted identifier only names a binding, never a keyword or a
  builtin member: `@"type"` can name all of these, and `x.@"type"` is
  always that member (`t.@"type"` the field, `t.type` the type of `t`).
- The other builtin members are bindings too (lib/builtin.nox declares
  them, grouped by the kinds that have them), and a binding is never
  declared twice: a declaration attached to a type that already has a
  member of that name is an error; quoted, it is your own (`S.@"size" := ...`,
  reached as `S.@"size"`, while `S.size` stays the builtin). A method
  needs no quotes: a procedure whose first parameter is `Self`, `*Self`,
  `*mut Self` (or the type by name) may take the name of a type member,
  `Stack(T).size := proc(this: *Self) -> usize`. Values reach it
  (`s&.size()`), the type keeps the builtin (`Stack(i32).size` is the
  byte size, `Stack(i32).@"size"` the method). This exception is
  provisional and may change. Value members (`len`, `ptr`, `has`) clash
  even for methods. The names:
  - every type: `size`, `align`, `name`, `kind`, `decls`, `supports`,
    `has`, `is`, `bitcast` (and `type`, above);
  - integers: `from`, `truncate`, `bits`, `signed`, `min`, `max`,
    `wrapping`, `saturating`, `checked`; floats: `from`, `bits`,
    `signed`, `inf`, `nan`;
  - pointers and slices: `from`, `child`, `mutable`, `volatile`,
    `unconst`, and a slice's `s.len`, `s.ptr`; optionals: `from`,
    `child`, `unconst`, and `o.has`;
  - arrays: `len`, `child`, `a.len`, `a.ptr`; vectors: `from`, `len`,
    `child`, `splat`; tuples: `len`, `fields`; procedure types: `from`,
    `params`, `return_type`;
  - structs: `fields`; unions: `variants`, `tag_type`, `tag_of`.

  So a struct or union of your own can declare `len`, `from` or `min`
  (`List.len`, `String.from`), and only `fields` (a struct) or
  `variants`, `tag_type`, `tag_of` (a union) and the every-type names
  need quotes, unless it is a method. Struct fields and union variants only clash with `type`:
  they are reached through values, which have no builtin members (but a
  slice's, array's, tuple's or optional's). In a `with` block,
  a declaration named like an every-type member that isn't a method
  (`T.size := 4`) is an error at once; another clash (`(*[]T).len := ...`) when the method is first
  used for a type that has that member.
- Type introspection for constraints:
  - `T.kind`: a `builtin.TypeKind` (a union declared in `lib/builtin.nox`):
    `.int`, `.float`, `.bool`, `.char`, `.void`, `.pointer`, `.slice`,
    `.many_pointer`, `.array`, `.vector`, `.unsized` (`[]T`, as in `str`),
    `.optional`, `.struct`, `.union`, `.tuple`, `.proc`, or `.comptime` for
    the types that only exist at compile time (`type`, `namespace`, `int`).
    `T.kind == .int` tests it, and a `switch T.kind` must cover every kind
    (or have an `else`), like any switch on a union, even though only the
    matching prong is compiled. (A keyword is declared as a name with
    `@"..."`, `@"struct":`, and written plainly after a dot: `.struct`.)
  - `T.has`, one member (from the compiler, as seen where it is asked):
    `T.has.field("x")` (a struct field or union variant; `T.has.field("x",
    f32)` with that type), `T.has.decl("len")` (a declaration attached to
    the type: a method, constant or nested type, generic methods included)
    and `T.has.method("area", proc(T) -> f64)` (a declaration of exactly
    that type).
  - `T.is`, what the type is and can do: a namespace every type has,
    declared in `lib/builtin.nox` (see Guards).
  - `T.supports(.op)`: whether values of `T` accept an operation. Each
    operation has its own name, so unary and binary forms never mix:
    `.add` `.sub` `.mul` `.div` `.rem` (`x + y` ...), `.neg` (`-x`),
    `.bit_and` `.bit_or` `.bit_xor` `.bit_not` (`~x`), `.shl` `.shr`,
    `.eq` (`==`, `!=`), `.order` (`<`, `>`, `<=`, `>=`), `.and` `.or`
    `.not` (`!x`). Unsigned integers support `.sub` but not `.neg`.
    The operation is a `builtin.Operation` (a union in `lib/builtin.nox`,
    which lists them), so an unknown name is a compile error.
- Ordinary procedures run at compile time when their result is needed
  there (constants, array lengths, constraints). One whose return type is
  marked `compl` (`-> compl bool`) always does: its result is known at
  compile time wherever it is called, like a parameter marked `compl`. It
  can be a number, a bool, a text (`compl str`, or `compl *str` for a
  pointer), a type, a procedure, or a union, optional, struct, tuple or
  array of these. An array or a struct is data of the program: `table(T)[i]`
  copies one item, and `table(T)&` may be kept. So what is worked out once
  for each `T` serves the compiler and the program alike:

  ```nox
  letters := proc(T: type) -> compl [count(T)]u8 { ... };
  signature_of := proc(T: type) -> *str { return (*str).from_unchecked(letters(T)&[..]) };
  ```
- `and` and `or` don't compile their right side when the left one decides
  at compile time: `T.kind == .int and T.signed` is false for `bool`
  without asking `bool.signed`. The interpreter handles
  declarations, assignments (to variables, array elements and struct
  fields), `if`, `switch`, `while`, `for` over ranges and arrays,
  `break`/`continue`, `return`, optionals, results and `try`, integer and
  float arithmetic (floats rounded to their type as at run time; a
  result of -0.0 is left to run time); a panic is a compile error.
- `switch` and `if` on compile-time values only compile the selected branch
  (but every arm of a `switch` on a known number: `switch n & 3`).
  A `switch` on a value that exists only while compiling (a type, an `int`)
  tests its prongs in order while compiling (ranges too); a capture names
  the value, and with no prong taken and no `else` it is an error.

### Guards

Generic code needs no annotations: a body that doesn't fit its arguments
fails to compile, with a note leading back to the call that instantiated
it. Good practice is still to say what a type parameter must offer, at
the top of each `with T: type` block and of each procedure returning a
type, wherever the body would otherwise fail (a `/` on a type without
it): the error then comes before anything is built, at the user's call,
in the user's terms. `require` is Nox code in `lib/builtin.nox`
(`builtin.require`, also in `std` and `std.prelude`), and the only guard;
what it checks are questions every type answers:

- `require(ok: compl bool, message: str = "")` stops compilation when `ok`
  is false. It is the only procedure that does.
- **Predicates** answer with a `bool` known at compile time; they work
  anywhere (`if K.is.hashable() { ... }`) and compose with `and`, `or`
  and `!`. Every type has the standard ones in `T.is` (`lib/builtin.nox`,
  procedures returning `compl bool`):
  - kinds: `T.is.integer()`, `T.is.float()`, `T.is.number()` (an integer
    or a float), `T.is.signed()`, `T.is.unsigned()`, `T.is.boolean()`,
    `T.is.pointer()`, `T.is.many_pointer()`, `T.is.slice()`,
    `T.is.array()`, `T.is.vector()`, `T.is.optional()`, `T.is.struct()`, `T.is.union()`,
    `T.is.tuple()`, `T.is.proc()` (keywords after a dot are names);
  - traits, methods checked by name **and signature**, which the number
    types have (lib/builtin.nox), slices have in part (`eq` and `order`,
    std/mem.nox) and any type can declare: `T.is.equatable()`
    (`eq: proc(T, T) -> bool`), `T.is.comparable()`
    (`order: proc(T, T) -> Order`), `T.is.arithmetic()` (`add`, `sub`,
    `mul`, `div: proc(T, T) -> T`), `T.is.negatable()`
    (`neg: proc(T) -> T`), `T.is.bitwise()` (`bit_and`, `bit_or`,
    `bit_xor`, `bit_not`), and `T.is.hashable()` (what `x.hash()`
    hashes, std/hash.nox).
- `T.has.method("area", proc(T) -> f64)` and `T.has.field("x", f32)`: one
  member with exactly that type (when it exists with another, the error
  says which).
- A trait of your own is a procedure taking the type: `shape(T)`.
- Operators are the language's own question: `T.supports(.div)` is about
  `a / b`, `T.has.method("div", ...)` about `a.div(b)`.

```nox
shape := proc(T: type) -> bool {               // a trait: a predicate made of others
    return T.has.method("area", proc(T) -> f64) and T.has.method("scale", proc(*mut T, f64) -> ());
};

with T: type {
    require(shape(T));
    total_area := proc(shapes: *[]T) -> f64 { ... };
}

Ring := proc(T: type, N: compl usize) -> type {
    require(T.is.number());
    require(N > 0, "a Ring holds at least one item");
    return struct { items: [N]T, head: usize = 0 };
};
```

A failing requirement is reported at the call that chose the type. The
headline is the message given to `require`, or else the requirement as
written; the notes then explain it: every predicate call that returned
false while it was evaluated, with the real types, down to the one that
decided. Only the calls a predicate makes in its `return` expression
count (its helpers in loops and conditions don't), so a predicate
explains itself by being written as `return a and b`:

```text
error: 'total' can't be used with T = Money: `numeric(T)` is false
    _ = total(a, b);
note: because `Money.is.comparable()` is false
note: because `Money.has.method("order", proc(Money, Money) -> Order)` is false
note: required at money.nox:12:5
```

What a failing requirement means depends on where it is: on a
declaration attached to a bare `T` (`T.neg := ...` in lib/builtin.nox,
after `require(T.supports(.neg));`), the declaration doesn't exist for that
type (`u8` has no `neg`, and using it says which requirement excludes it);
everywhere else, it is a compile error at the call. A procedure whose
arguments are all known at compile time and that returns nothing (as
`require`) runs at compile time where it is called, so requirements also
work at the top of a procedure taking `T: type`. Messages can be
f-strings, which are known at compile time when everything in them is:
`require(N > 0, f"a Grid of {T.name} needs at least one row")`.

## Modules

- `import` is an ordinary (builtin) procedure,
  `import: proc(path: str) -> namespace`. Since `str` is compile-time
  only, `path` is a compile-time argument: any string known at compile
  time works (`import(NAME)`, `import("s".cat("td.nox"))`). A path names a
  file, `.nox` included, found next to the importing file, then in `lib/`:
  `import("std.nox")` is the standard library. The two names without an
  extension are the compiler's: `import("builtin")` (lib/builtin.nox) and
  `import("c")` (C's types); a `.h` path is a C header. Like any procedure it can be stored in a
  constant (`load := import;`) and has a type (`import.type`).
- `import("root")` is the program's root module: the file given to `nox
  build` or `nox run` (Zig's `@import("root")`). A library reads what the
  program chose through it, as `std` reads `options` (stdlib.md): `root
  := import("root");` then `if root.has.decl("options") { ... }`. Only what
  the root exports is seen, as from any import, and a root without an
  `export` list can still be imported this way (it shows nothing).
- A module answers `m.has.decl("name")` (whether it exports that name),
  known at compile time, as types do.
- Importing a module loads it, and the modules it imports at its top
  level, right away: the methods their `with` blocks give to types
  (`x.hash()`, `i32.parse(text)`) exist from then on, whether or not one
  of their names is used.
- A module, like a `namespace { }`, is a value of type `namespace`
  (compile time only): `std.type == namespace`, and a procedure can take
  one as a compile-time parameter, `proc(m: namespace)`, called with a
  module's name (`f(std)`): each one it is called with makes a copy of the
  procedure, as for types.
- `export { a, b }` lists what importers see: the namespace `import`
  returns holds only those names. A file has at most one such list, and
  importing a file without one is an error (it would give nothing). An
  exported name must be declared in the file. Anything else
  is private, including what the file gets through `using` (never
  re-exported), and `m.private` is an error that says it isn't exported.
- `import("c")` holds C's types, for `extern` declarations: `char`,
  `schar`, `uchar`, `short`, `ushort`, `int`, `uint`, `long`, `ulong`,
  `longlong`, `ulonglong`, `size_t`, `ssize_t`, `ptrdiff_t`, `intptr_t`,
  `uintptr_t`, `float`, `double`, `longdouble`, `bool`. The integers are
  distinct types with the size and signedness of the C type on the target
  the C compiler builds for (`c.long` is 32 bits on Windows, 64 elsewhere),
  described in `grammar/backend.json`; see Procedures for their conversions.
  The target is the one chosen by `--target` (see the [tooling reference](tooling.md)).
- **C headers**: `import("stdio.h")` (a path ending in `.h`: next to the
  importing file, else the C compiler's) gives a namespace translated from
  the header, which the target's C compiler preprocesses (with the
  program's `--cflag`s: `-I`, `-D`):

  | C | Nox |
  |---|---|
  | functions, `extern` variables | `extern` declarations (variadic ones end with `..`); asm labels are followed (`scanf` links `__isoc99_scanf`) |
  | `struct s`, `union u` | `struct_s := struct.ordered { ... }`, `union_u := union.raw { ... }` (tags get a prefix, since C keeps them apart from other names); anonymous members become `using` fields, in structs and unions |
  | `typedef` | a constant naming the type (`mode_t := c.uint;`) |
  | `int8_t` ... `uint64_t`, `size_t`, `uintptr_t`, `ssize_t`, `intptr_t` | Nox's own types, as in Zig: `uint64_t := u64;`, `size_t := usize;` (when the header's type has that size and sign) |
  | `enum` constants | `c.int` constants; the enum type is `c.int` |
  | `#define N (4 * 16)`, `#define S "x"` | constants (integers, floats, C strings), computed as C computes them on the target. A string is a `c.str` (`S: c.str = "x";`), its 0 in its type: it passes to a `const char *` as it is, and `S.items()` is its text. Numbers: `(-7 % 3)` is -1, `(0u - 1)` 4294967295, `((unsigned char)300)` 44, function-like macros expanded (`VK_MAKE_API_VERSION(0, 1, 1, 0)`) |
  | `static const` numbers | typed constants: `static const WGPUBufferUsage WGPUBufferUsage_Storage = 0x80;` is `WGPUBufferUsage_Storage: WGPUBufferUsage = 128;` |
  | `const` structs and arrays of numbers, `static` or not | constants with their value, when every field and item is given: `const GUID IID_IUnknown = { 0, 0, 0, { 0xc0, ... } };` (what Windows' `DEFINE_GUID` writes after `#define INITGUID`) needs no library. Any other is its `extern` declaration, or left out if `static` |
  | `char`, `signed char`, `unsigned char` | `u8`, `i8`, `u8` (as Zig) |
  | `T *`, `const T *`, `void *` | `?[*mut]T`, `?[*]T`, `?[*mut]u8` (C's pointers can be null and point to arrays; `c.void(p)` makes any pointer a `void *`: `[*mut]u8`, or `[*]u8` from a read-only one; back is `(*mut T).from(v)`) |
  | `T (*)(A)` | `?*proc(A) -> T` |

  Layouts are C's, `#pragma pack`, `packed` and `aligned` on a struct,
  union or field included (`BITMAPFILEHEADER.size` is 14). A struct with
  one that can't be followed (a `packed` on a single field, an `aligned`
  on a bitfield) is a compile error if used.
  Bitfields become packed fields reached through `using` (`s.flags` still
  works), placed as C places them: by the System V rules (a bitfield
  follows the bits before it, of any type, a plain field's too, while it
  fits a value of its own type there), or Microsoft's on Windows (a unit
  per declared type, and a bitfield of another size starts a new one). A function-like macro whose body is an
  expression becomes a generic procedure (all arguments of one type `T`,
  returning `T`, or `bool` for a comparison): `S_ISDIR(st.st_mode)`.
  What Nox can't express (`va_list`, `_Complex`, macros with casts or
  statements, ...) becomes a constant that is a compile error, with the
  reason, only if it is used. `va_list` stays out for good: Nox procedures
  are never variadic, so a Nox program never has one to pass. A pointer to a
  procedure that takes one is `?[*mut]u8`, a plain address, so the struct it is in can be used. `static`
  and `inline` functions are left out, and so is anything else `static`
  but those numbers, structs and arrays. A struct only declared is a `struct.opaque`, and C pointers to it (or to
  a typedef of it) are single pointers: `DIR *` is `?*mut DIR`. The
  translation is cached; `nox` checks every struct's layout against the C
  compiler's when the C code is compiled.
- `namespace { decls }` groups declarations. Namespaces can get more members
  later with `ns.name := value`. What is in one is checked as the file's own
  declarations are, whether something uses it or not. Two that take each
  other's place (`sys := win if builtin.target.os == .windows else posix;`)
  can each use what only its system has: the one that only such a branch
  names is left out of the check for the other systems.

## Program entry

`main := proc()`, `proc() -> Result(E)` or `proc(argv: *[]*[]u8)` (the
arguments as bytes: a program can be given any). When `main`
returns an `err`, it is printed (not on a chip, whose program would then
hold the code that formats it) and the exit code is 1. A `main` that
returns a number, `proc() -> i32` or `proc() -> Result(E, i32)`, gives
the exit code itself. `nox test` runs
every top-level procedure whose name starts with `test` (and takes no
parameters); `--filter TEXT` runs only those whose name contains TEXT. A
test fails when it returns an `err`, or when it leaves allocations of
`std.testing.allocator` unfreed; it is skipped when it returns
`std.testing.skip(reason)`.

In `debug` and `safe` builds, `main` returning an error (or a failing
test) also prints an **error return trace**: where the error was returned,
then each `try` that passed it on. An error handled on the way, without
`try`, leaves nothing in it.

```text
error: .parse_int(.empty)
error return trace:
    at parse.nox:16:9
    at parse.nox:23:10
    at parse.nox:28:9
```

## Runtime safety

Build modes are described in the [tooling reference](tooling.md).

In `debug` and `safe` builds, these panic with a message and exit code
134: out-of-bounds indexing or slicing, unwrapping `null`, reading an
inactive union variant, integer overflow, division by zero, shifting by the
bit width or more, `T.from(x)` when `x` doesn't fit, reaching the end of a
procedure that must return a value. A stack overflow or an access to
memory the program doesn't have panics too (`stack overflow`,
`segmentation fault at address 0x10`), after what was printed is
flushed, instead of the OS killing the program silently (in programs and
tests, not libraries; not under `--sanitize`, whose own handlers report
it; an overflow on a thread started outside `std.thread`, by C code, is
still a plain crash). `std.panic(msg)` (which, like
`std.assert`, reports the location of its caller) panics in every mode.

What can only panic doesn't compile, in any build mode, even in a branch
that may never run: the compiler follows what it knows of each value
through a procedure, and through the first statements of the ones it
calls.

```nox
last := proc(items: *[]i32) -> i32 {
    return items[items.len]*;       // error: index items.len out of bounds
};

divide := proc(a: i32, b: i32) -> i32 { return a / b; };

main := proc() {
    _ = divide(10, 0);              // error: 'divide' always panics here: division by zero
};
```

`std.panic(msg)`, `std.unreachable()` and `std.assert(false)` do compile:
they are there to stop the program. A test that wants to see a check fail
puts the value in a `static`, which the compiler doesn't follow
(`static zero: i32 = 0;`, then `10 / zero`). In generic code it is an
error if every instance would fail, or if one surely gets there: a loop
that never runs for `N` = 1 is none. The
[safety catalogue](safety.md) has what is followed and what isn't (C17).

In `fast` and `small` builds, the checks are gone and breaking those
rules is undefined behavior, as in Zig: the optimizer may assume it never
happens. `builtin.set_runtime_safety(enabled)` turns the checks on or off
for the rest of the enclosing block, whatever the mode (Zig's
`@setRuntimeSafety`). At a file's top level, it does so in every
procedure of the file (closures and generic instances included), so
`builtin.set_runtime_safety(true);` keeps one module checked in a `fast`
build; a block inside can still change it. A file sets it once (both
ways is an error), and `nox audit` lists a top-level `false`. Code of
other files that the file calls keeps its own setting.

## GPU kernels

A kernel is a procedure the GPU runs, once for each item of a grid.
`proc.kernel(64)` marks one, with the size of its workgroup: 1 to 3
numbers known at compile time.

```nox
std := import("std.nox");
using std.prelude;
builtin := import("builtin");
gpu := builtin.gpu;

Particle := struct { at: Vec(2, f32), speed: Vec(2, f32) };

move := proc.kernel(64)(particles: *mut []Particle, time: *f32, id: gpu.Ids) {
    p := particles[id.global.x] orelse return;
    p*.at += p*.speed * Vec(2, f32).splat(time*);
};
```

The compiler writes the kernel and the procedures it calls as a WGSL
module, a constant of the program: `builtin.gpu.kernel(move)` is a
`builtin.gpu.Kernel` with its `name`, `wgsl`, workgroup `size` and
`checks`. A GPU library gives it to the GPU (the gpu library's
`device.kernel(move)`); WebGPU takes WGSL in a page and, through
wgpu-native, on Vulkan, Metal and Direct3D 12. (`fxc` is another text, for
Direct3D's older compiler, when `wgsl` has a write that it refuses.) A
kernel isn't called.

- **Parameters** are the kernel's bindings, in order: `*[]T` a buffer it
  reads, `*mut []T` one it writes too, `*T` and `*mut T` a buffer of one
  value. A struct in a buffer has the layout it has on the CPU, so both
  use the same type. A buffer can't hold a `bool`, a `usize` (32 bits on
  the GPU), a union whose tag isn't a `u32` (`union.tag(u32)`) or one with
  payloads.
- **Uniform buffers**: `*gpu.Uniform(T)` is a buffer of one `T` too, bound
  as WGSL's `var<uniform>`: `camera: *gpu.Uniform(Camera)` reads
  `camera*.eye`, and the whole one is `camera*.value`. Some GPUs read one
  faster, and it leaves the storage buffers, of which a device may have only
  8, for others. It can't be written, holds 64 KiB at most, and the items of
  an array and the structs in it start 16 bytes apart: a `T` where they
  don't is an error, which names the field.
- **Textures and samplers** are parameters too, behind a pointer (see
  below).
- **Ids**: a parameter of type `builtin.gpu.Ids` takes no binding. It has
  the invocation's `global` id in the grid, its `local` one in the
  workgroup and that as a number (`local_index`), the workgroup's
  (`group`) and how many workgroups there are (`groups`).
- **Workgroup memory** is a global `static.group tile: [64]u32;`, shared
  by the invocations of a workgroup and zeros when it starts. It has no
  initial value, and code the CPU runs can't use it. `static.group tile:
  [2000]u32 = undefined;` leaves the zeros out, for a kernel that fills it
  before it reads (a page's WebGPU still writes them).
- **A variable of each invocation**, outside procedures, is a
  `static.thread steps: u32 = 0;` (WGSL's `var<private>`): the procedures
  a kernel calls use it without passing it on, and each invocation starts
  with the value written. On the CPU each thread has one, which keeps its
  value from one call to the next.
- **Barriers**: `builtin.gpu.barrier()` waits for the whole workgroup, and
  shows each invocation what the others wrote to workgroup memory;
  `builtin.gpu.storage_barrier()` does it for the buffers, and
  `builtin.gpu.texture_barrier()` for storage textures. A barrier in a loop
  or an `if` needs all of the workgroup to get there, and a browser refuses
  a kernel where it can't see that they do. When they go by a number that one
  of them put into workgroup memory, `n := builtin.gpu.group_load(count&)`
  reads it for them all (WGSL's `workgroupUniformLoad`, a barrier itself).
- **Atomics** are `builtin.atomic_*` and `std.atomic.Value`, on a `u32` or
  an `i32` in a buffer or in workgroup memory, always `.relaxed`.
- **A struct of pointers** passes a kernel's buffers on together: `world :=
  World{ .map = map, .pool = pool };` in the kernel, then `look(world, at)`
  or `world&.look(at)`. It can have textures, other structs and plain fields
  too. The GPU has no such pointers: the compiler writes `look` for the
  buffers it is given, and nothing of them is left at run time. So it must
  see where they go: the struct is a local or a parameter, and what its
  pointers go to stays as it was made (its other fields can change). One
  picked by an `if`, kept in an array or returned is an error.
- **Subgroups** are the invocations a GPU runs in step, 4 to 128 of a
  workgroup (see below).

**Textures.** `builtin.gpu` has WGSL's texture types. A kernel takes a
pointer to one: `*` reads it, `*mut` writes a storage texture.

```nox
std := import("std.nox");
using std.prelude;
builtin := import("builtin");
gpu := builtin.gpu;

// Each pixel, the average of itself and the 4 to its right.
smear := proc.kernel(8, 8)(
    photo: *gpu.Texture2d(f32),
    out: *mut gpu.StorageTexture2d(.rgba8unorm),
    id: gpu.Ids,
) {
    at: Vec(2, u32) = [id.global.x, id.global.y];
    if !(at < photo.size()).all() {
        return;
    }
    sum := Vec(4, f32).splat(0);
    count: f32 = 0;
    for dx: u32 in 0..5 {
        sum += photo.load(at + [dx, 0])? orelse break;    // past the edge
        count += 1;
    }
    out.store(at, sum / Vec(4, f32).splat(count));
};
```

- `Texture1d(T)`, `Texture2d(T)`, `Texture2dArray(T)`, `Texture3d(T)`,
  `TextureCube(T)`, `TextureCubeArray(T)` and `TextureMultisampled2d(T)`
  give `Vec(4, T)`s, where `T` is `f32`, `u32` or `i32`; an `rgba8unorm`
  texture is one of `f32`s, from 0 to 1. `DepthTexture2d` and its
  `Array`, `Cube`, `CubeArray` and `Multisampled2d` kinds give one `f32`.
- `StorageTexture1d(format)`, `StorageTexture2d(format)`,
  `StorageTexture2dArray(format)` and `StorageTexture3d(format)` are read
  and written a pixel at a time. `format` is a `builtin.gpu.TexelFormat`.
  Every GPU can read and write the same one in `.r32float`, `.r32uint` and
  `.r32sint`; other formats, only some.
- `photo.load(at)` is a `?Vec(4, T)`, null outside the texture; it also
  takes the mipmap level, and the layer or sample of a texture that has
  them. `out.store(at, color)` writes a pixel; one outside the texture is a
  failed check. `size()`, `levels()`, `layers()` and `samples()` tell its
  sizes.
- `photo.sample(sampler, at, level)` blends the pixels around `at`, which
  goes from 0 to 1 across the texture, as a `*builtin.gpu.Sampler` says.
  Only a fragment shader may leave out `level`: the GPU then picks the one
  that fits. `sample_grad` takes how `at` changes from a pixel to the next instead of
  a level, `gather` gives one component of the four pixels it would blend,
  and `compare` and `gather_compare` compare a depth texture's with a
  number. Only textures of `f32`s and depths are blended.

- `ExternalTexture` is a frame of a page's video, read where it is: it has
  `size()`, `load(at)` and `sample(sampler, at)`, which takes no level and
  never blends from past the edge. The desktop has none.

A procedure takes textures and samplers the same way. The compiler finds
what a kernel does with each and declares it so; a library reads it from
`builtin.gpu.Kernel.uses`, and the texture type's kind from
`Texture2d(f32).layout()`. A sampler either compares or samples, not both.

**Subgroups.** Invocations that run in step can add up, compare and swap
what each has without memory in between. The device must be asked for it
(gpu's `Feature.subgroups`), and says itself how many a subgroup has.

```nox
std := import("std.nox");
using std.prelude;
builtin := import("builtin");
gpu := builtin.gpu;

static.group total: u32;

// Adds up `values`, a workgroup at a time: one atomic for each subgroup.
sum := proc.kernel(64)(values: *[]u32, out: *mut []u32, id: gpu.Ids, sub: gpu.SubgroupIds) {
    part := gpu.subgroup_add(values[id.global.x]*);
    if sub.index == gpu.subgroup_broadcast_first(sub.index) {
        _ = builtin.atomic_rmw(total mut&, .add, part, .relaxed);
    }
    gpu.barrier();
    if id.local_index == 0 {
        out[id.group.x]* = total;
    }
};
```

- A parameter of type `gpu.SubgroupIds` has the invocation's `index` in its
  subgroup and the subgroup's `size`. It takes no binding.
- `subgroup_add`, `subgroup_mul`, `subgroup_min`, `subgroup_max`,
  `subgroup_and`, `subgroup_or` and `subgroup_xor` make one value of all of
  theirs. `subgroup_exclusive_add` and `subgroup_exclusive_mul` take the
  invocations before this one, `subgroup_inclusive_add` and
  `subgroup_inclusive_mul` this one too. Sums and products wrap around,
  without a check.
- `subgroup_all` and `subgroup_any` join `bool`s, and `subgroup_ballot`
  gives a bit for each invocation.
- `subgroup_broadcast(x, n)` is the `x` of invocation `n`, known at compile
  time, `subgroup_broadcast_first(x)` that of the first there is. With a
  number known at run time, `subgroup_shuffle(x, n)` takes invocation
  `n`'s, `subgroup_shuffle_xor(x, mask)` that of `index ^ mask`, and
  `subgroup_shuffle_up(x, n)` and `subgroup_shuffle_down(x, n)` that of the
  one `n` before and `n` after. Where there is none, the value is anything.
- `quad_swap_x`, `quad_swap_y`, `quad_swap_diagonal` and `quad_broadcast`
  do it in fours: 2 by 2 pixels in a fragment shader, four in a row in a
  kernel.

An invocation that doesn't get to a call, because of an `if` or a loop it
left, isn't in it: the others do it without. Fragment shaders have subgroups
too, vertex shaders don't.

**WGSL of your own** goes into a kernel or a shader the way assembly goes
into a program. Inside a procedure, `gpu.wgsl(text, inputs, Outputs)` puts
the text into the procedure's own code:

```nox
add := proc(a: u32, b: u32) -> u32 {
    return gpu.wgsl("%[sum] = %[a] + %[b];", .{ .a = a, .b = b }, struct { sum: u32 }).sum;
};

mark := proc(hits: *mut []u32, i: u32) {
    gpu.wgsl("atomicOr(&%[hits][%[i] / 32], 1u << (%[i] % 32));", .{ .hits = hits, .i = i });
};
```

- `text` is a `str` known at compile time: statements, whose last `;` can
  be left out. A longer one can be a file of its own,
  `builtin.read_file("step.wgsl")`.
- `inputs` is a literal, and the text writes `%[name]` for its `.name`. A
  value is worked out before the text, once, and in the order written; a
  number without a type is one in WGSL too. A pointer is the place it
  goes to, as a binding is in WGSL: `%[hits][3]` of a `*[]u32`,
  `%[p].mass` of a `*Particle`, `&%[hits][3]` for a pointer. The text
  writes to it when it is a `*mut`. A texture or sampler is its name:
  `textureLoad(%[photo], at, 0)`. A part of an array isn't an input, only
  the whole one.
- `Outputs` is a struct type; the text writes each field as `%[name]`, a
  variable that starts as zero, and the call gives the struct (nothing
  without `Outputs`). A name in both is one variable, which starts as
  the input.
- What the text declares is its own, whatever else has the name. It can't
  `return`, or `break` out of a loop around it: an output says so, and
  the procedure does it.

A whole file of WGSL is given at the top level, and the functions in it
that the program calls are declared with `extern`:

```nox
gpu.wgsl(builtin.read_file("noise.wgsl"));
extern simplex: proc(p: Vec(3, f32)) -> f32;
extern splat: proc(out: *mut []Vec(4, f32), at: u32, color: Vec(4, f32)) -> ();
```

- A kernel that calls one gets it and what it uses of the file (functions,
  constants, structs, variables), so a file can have more in it. Texts
  inside the procedures of the same Nox file can call them too.
- The compiler compares the types: a `*mut []Vec(4, f32)` is a
  `ptr<storage, array<vec4f>, read_write>` there, a `*mut u32` to a
  variable a `ptr<function, u32>`, a texture `texture_2d<f32>`. A struct
  is the one of the text with the same fields, in any order.
- A function with a pointer to a buffer or to workgroup memory, or with a
  texture, is written once for each that it is given, since not every
  WGSL compiler has such parameters. A binding of the file's own is an
  error where a kernel would need it: a kernel's bindings are its
  parameters. Workgroup memory is a `static.group`, given to the function
  as a pointer: the file's own `var<workgroup>` isn't set to zero on every
  device.

Nothing checks what the text does: an index out of bounds is WebGPU's to
deal with, and what is wrong with the WGSL itself is found by the GPU
library as it makes the kernel, or by the browser. In debug and safe builds
a text that writes to a buffer is skipped after a failed check, as other
writes are, unless it has a barrier. WGSL isn't for code the CPU runs: that
is an error.

**What a kernel can use.** Most of the language, in the kernel and in any
procedure it calls, the library's included (`std.math`, `std.math.vec`):
`u32`, `i32`, `f32`, `f16`, `bool`, `usize`, vectors of 2 to 4 items,
arrays, structs, tuples, optionals, unions, `Result` and `try`, generic
procedures, pointers and slices given to procedures, `if`, `switch`,
loops, labels, `defer`, constants. What it can't is an error where it is
written, with the calls that lead there, and every kernel of the program's
files is checked, used or not:

- the GPU has none: integers and floats of 8, 16 (but `f16`) and 64 bits,
  text, the heap, plain `static` variables, recursion, procedure values,
  `union.raw`. A number without a type is a `f64` if it has a point
  (`x := 0.5;`): write `x: f32 = 0.5`;
- not yet: a pointer as a result, a pointer to one of two places (`p := a
  if x else b;`), a procedure that uses the locals around it.

A procedure isn't given two pointers to one variable of the kernel's when
it writes through one of them (`both(n&, n mut&)`): that is an error, since
WGSL has no such pointers. Two items of an array (`swap(a[i] mut&, a[j]
mut&)`) are fine while `i` and `j` differ, which debug and safe builds
check. Buffers and workgroup memory have no such rule.

A union with payloads takes more memory there than on the CPU: WGSL can't
lay one payload over another, so it is a struct of the tag and a member for
each type its variants hold (variants that hold the same type share one).

**Checks.** In debug and safe builds a kernel has the CPU's checks: an
index out of bounds, an integer overflow, a division by zero, a shift too
large, a null unwrapped, a union read as another variant, a pixel stored
outside its texture, `assert`, `panic`. An invocation that fails one writes
nothing more to buffers, textures and workgroup memory. As it ends, it adds itself to a buffer that the library
reads (the gpu library's `device.kernel_fault(s)`): how many failed, and of
the first the kernel, its id, and which check it was, with file and line.
The others go on. It also leaves its loops, but not in a kernel with a
barrier, which all of a workgroup must reach: there an endless loop stays
endless. `-O fast` and `-O small` leave the checks out, and so does
`builtin.set_runtime_safety(false)` at the top of a file for its
procedures.

## Vertex and fragment shaders

The other two kinds of procedure the GPU runs draw triangles.
`proc.vertex` marks the one that runs for each corner and says where on the
screen it lands, `proc.fragment` the one that runs for each pixel inside
and gives its color. `builtin.gpu.shader(s)` compiles one: its WGSL
(`.wgsl`) and what a library needs to draw with it (gpu's
`device.drawing(place, shade, ...)`).

```nox
std := import("std.nox");
using std.prelude;
builtin := import("builtin");
gpu := builtin.gpu;

Camera := struct { size: Vec(2, f32), away: Vec(2, f32) };
Quad := struct { at: Vec(2, f32), uv: Vec(2, f32) };
Corner := struct { place: gpu.Position, uv: Vec(2, f32) };

place := proc.vertex(camera: *Camera, quad: Quad) -> Corner {
    at := (quad.at - camera*.away) / camera*.size;
    return .{ .place = .{ .x = at.x * 2 - 1, .y = 1 - at.y * 2 }, .uv = quad.uv };
};

shade := proc.fragment(photo: *gpu.Texture2d(f32), smooth: *gpu.Sampler, corner: Corner) -> Vec(4, f32) {
    color := photo.sample(smooth, corner.uv);
    if color.w < 0.5 {
        gpu.discard();
    }
    return color;
};
```

- A pointer is a binding, as in a kernel: a buffer, a texture or a
  sampler. Each of the two has a list of its own (WGSL's group 0 for the
  vertex shader, group 1 for the fragment shader), so what both read is
  given twice. A vertex shader only reads.
- A value of a vertex shader is read from a vertex buffer, one for each
  such parameter, anew for each corner or each instance as the library is
  told: `u32`s, `i32`s, `f32`s, `f16`s, vectors of them, and structs and
  arrays of those. `gpu.VertexIds` has the numbers of the vertex and the
  instance.
- A vertex shader returns a `gpu.Position`, or a struct with one field of
  that type, whatever its name: from -1 to 1 across the screen, `y` up,
  `z` from 0 to 1 the depth, all divided by `w` (1 unless given).
  `Position.from(v)` makes one of a `Vec(4, f32)`.
- The fragment shader takes that struct. In it, numbers with a point are
  blended between the three corners, whole numbers and `bool`s are the
  first corner's, and the `Position` is the pixel's: `x` and `y` in
  pixels from the top left (the middle of the first is 0.5, 0.5). It may
  take a `gpu.Position` alone, or nothing. `gpu.PixelIds` says whether it
  is the triangle's front, and which sample of the pixel it is.
- A fragment shader returns a color (a number or a vector), a struct of
  several, each for a target in order, or nothing. A field of type
  `gpu.Depth` is the pixel's depth. `gpu.discard()` leaves the pixel as it
  was, from any procedure.
- `gpu.dpdx(v)`, `gpu.dpdy(v)` and `gpu.fwidth(v)` say how much `v` differs
  in the pixels beside this one (an `f32` or a vector of them), in fragment
  shaders only. The pixels
  beside each other all have to get there: after an `if` or in a loop that
  some of them leave, the GPU gives anything (NVIDIA's gives 0). So it is
  with a `sample` that isn't given its level: take the color before the
  `if`, or say the level. On Direct3D 12, NVIDIA's gives 0 even for a slope
  taken before an `if` when only code in it uses it: use it outside too.

Else they are as kernels are: the same procedures and types, errors where
something can't run there, and the CPU's checks in debug and safe builds.
Barriers and `static.group` are a kernel's. A pixel that fails a check is
left as it was, and reported. The triangles of a corner that fails one
aren't drawn, and it is reported where the device lets vertex shaders
write to buffers, which pages don't: `builtin.gpu.Shader` has the WGSL
that does (`reporting`) beside the one that doesn't.

## Builtins (`builtin.nox`)

Only what Nox code can't express; everything else, printing and panics
included, is written in Nox in `lib/std.nox`. Sizes and names of types are
type members (`T.size`, `T.align`, `T.name`). The module is
`lib/builtin.nox`, loaded into every program. A declaration there without
a value is provided by the compiler, and declared so that it can be read
and found like any other name: each builtin procedure with its type
(`compile_error: proc(message: str) -> Never;`, whose parameters the
compiler checks calls against), the compiler's types (`Field`, `Variant`,
`Decl`, `Format`), the primitive types (`i32: type;`) and the properties
every type has (`with T: type { T.size: int; ... }`). The compiler refuses
a declaration it doesn't provide and a builtin it implements that isn't
declared, so the file is the full list. The rest is ordinary Nox:
`Never`, `Order`, the methods of the number types, `mode` and `target`
(see Building in the [tooling reference](tooling.md)) and their types `OptimizeMode`, `Os`,
`Arch` and `Endian`.

- `import(path)`: see Modules; the only builtin visible without `builtin.`.
- `call(f, args)`: `f(args...)` with the items of the tuple `args`
  (`builtin.call(add, (1, 2))`): how a procedure and its arguments are
  kept to run later (`Thread.spawn`, `Stream.async`), closures being
  unable to outlive their procedure.
- Atomics, on integers, `bool` and pointers of 1 to 8 bytes, with C11's
  memory orders (`builtin.AtomicOrder`: `.relaxed`, `.acquire`,
  `.release`, `.acq_rel`, `.seq_cst`, known at compile time):
  `atomic_load(p, order)`, `atomic_store(p, value, order)`,
  `atomic_rmw(p, op, value, order)` (`builtin.AtomicRmwOp`: `.xchg`,
  `.add`, `.sub`, `.bit_and`, `.bit_or`, `.bit_xor`, `.nand`, `.max`,
  `.min`; returns the old value), `atomic_cmpxchg(p, expected, new,
  success, failure)` and `atomic_cmpxchg_weak` (null when it swapped, else
  the value found), `fence(order)`, `spin_hint()`. `std.atomic.Value(T)`
  wraps them.
- `branch_hint(hint)`, the first statement of a block: how often the
  block runs (`builtin.BranchHint`: `.likely`, `.unlikely`, `.cold`).
  In an `if`/`else` branch, a `switch` prong or a loop body it says how
  the block's code is placed (through C, a hot or cold label for GCC;
  Clang ignores it); first in a procedure body,
  a hot or cold procedure. Elsewhere it's an error.
- `args()`: the command line arguments.
- `caller_location()`: `"file:line:col"` of the call; used as a default
  argument, of the caller (`panic := proc(msg: *str, location: *str =
  builtin.caller_location()&)`).
- `compile_time()`: true while code runs at compile time.
- `is_test()`: true in a program built by `nox test` (`std.testing.is_test`).
- `is_step()`: true in a program that a step of `build.nox` runs
  ([tooling.md](tooling.md#steps)).
- `is_fuzz()`: true in a program built by `nox test --fuzz` (`std.testing.fuzz`
  searches for failing inputs instead of running the ones it has).
- `compile_error(message: str)`: stops compilation.
- `compile_log(message: str)`: shows the message while compiling, as a
  warning at the call (so `-Werror` builds can't keep one): in code run at
  compile time, each time it runs (`compile_log(f"{T.name}: {T.size}")` in
  a type function); elsewhere once where it is compiled. Nothing at run
  time. Zig's `@compileLog` stops the build instead.
- `stack_need(p)`: the most stack a call through the procedure pointer
  `p` can use, in bytes, as `nox stack` counts it on the program built
  (calls into C libraries left out).
  Of a procedure named there (`stack_need(run&)`) it is known at compile
  time, so it can size a static array, a task's own stack:
  `static stack: align(8) [builtin.stack_need(run&) + 72]u8`. The build
  measures the program first (each such answer 4096 until then), then
  makes it again with the answers, measuring once more until none grows
  (the optimizer may inline differently); a procedure whose
  need has no limit (recursion, frames that grow at run time, a call
  through a pointer C gave it) is a compile error there, and so is, in a
  program built through C, a C compiler without `-fstack-usage`. A local
  array whose length depends on it isn't followed. Of a pointer known
  only at run time it reads a table the build fills in after compiling
  the program once more, 0 where the need isn't known (and in C from
  `nox c`). `std.stream.Evented` sizes each task's stack that way.
- `call_stack(out: *mut []usize) -> usize`: the procedures on the call
  stack, innermost first (from the caller of `call_stack`), as the
  addresses where they start, written to `out`; how many. The machine
  code Nox makes follows its frame pointers, up to the first caller that
  isn't Nox's (C's `main`); a build through C reads the stack with
  libgcc's unwinder. 0 on bare metal and WebAssembly. In an
  optimized build, a procedure that became part of its caller, or whose
  last act was the call, isn't there.
- `proc_name(start: usize) -> *str`: the procedure of the program that
  starts at `start`, as `List(u8).append (std/list.nox)`, or `""` (C's
  functions, copies the C compiler made). Using it puts a table of every
  procedure in the program. std's `DebugAllocator` shows leaks and double
  frees with these two.
- `sqrt(x)`: the square root of an `f32` or `f64` (an untyped float is an
  `f64`), correctly rounded as IEEE 754 asks: the processor's instruction
  (SSE2's `sqrtsd`, AArch64's `fsqrt`, Arm's VFP, RISC-V's D;
  WebAssembly's `f64.sqrt`), worked out by the compiler when `x` is
  known. `sqrt(-0.0)` is `-0.0`, below zero it's NaN. On a processor
  without the instruction it is the C toolchain's `sqrt`. `std.math.sqrt`
  is it.
- `floor(x)`, `ceil(x)`, `trunc(x)`, `round_even(x)`: an `f32`, an `f64` or
  each item of a `Vec` of them made whole, as one instruction, and
  `has_rounding() -> bool`: whether the processors this copy of the
  procedure is for have it. Every AArch64 and WebAssembly has, and x86-64
  where it has `fma` (below), which is asked and used in the same way.
  `std.math.floor` and the others are the instruction where there is one
  and give the same bits elsewhere.
- `fma(x, y, z)`: `x * y + z` rounded once, of `f32`s, `f64`s or a `Vec` of
  them, as one instruction, and `has_fma() -> bool`: whether the processors
  this copy of the procedure is for have that instruction. Every AArch64
  has, and x86-64 in a procedure that takes a proof of `.avx2` or more
  ([Procedures for newer processors](#procedures-for-newer-processors)) or
  with `--cpu x86-64-v3`. `if builtin.has_fma()` leaves nothing of the other
  way in the program; `fma` where it is `false` stops the program.
  `std.math.fma` and `std.math.vec.fma` are the instruction where there is
  one and give the same bits elsewhere.
- `assemble(text: str)` at the top level: global assembly, added to the
  program as written (gcc's syntax: AT&T on x86). Its procedures are
  declared with `extern` and called like C ones:

  ```nox
  builtin.assemble(builtin.read_file("start.s"));
  extern fast_add: proc(a: u64, b: u64) -> u64;
  ```

  Assembly files can also be given on the command line,
  `nox build main.nox start.s` (also `run` and `test`; `.S` files are
  preprocessed): they are assembled separately and linked in. An `extern`
  that nothing defines is reported as such at link time.
- `assemble(text, inputs, Outputs, changes)` inside a procedure: inline
  assembly, the text's instructions in the procedure's own code (and in
  its callers' when it is `.inline`). The last three can be left out:

  ```nox
  in8 := proc.inline(port: u16) -> u8 {
      return builtin.assemble("inb %dx, %al", .{ .dx = port }, struct { al: u8 }).al;
  };

  add := proc(a: u32, b: u32) -> u32 {
      return builtin.assemble("leal (%[a],%[b]), %[sum]", .{ .a = a, .b = b }, struct { sum: u32 }, .{ .memory = false }).sum;
  };
  ```

  - `text` is a `str` known at compile time, written as in an assembly
    file: `%eax`, not C's `%%eax`.
  - `inputs` is a literal: a field named after a register (`.dx = port`)
    puts the value there; any other name is written `%[name]` in the
    text, which gets a register the compiler picks, named for the value's
    size (`%eax` for a `u32`, `%rax` for a `u64`; `w0` and `x0` on
    AArch64). A value is an integer, a float or a pointer, the size of its
    register (an integer literal takes it: `.dx = 0x3F8` is a `u16`); `eax`
    is the low 4 bytes of `rax`, so a `u32` goes in `.eax`. Inputs are
    evaluated left to right, before any of them is put in its register.
  - `Outputs` is a struct type whose fields are named the same way; the
    call gives one, read from the registers after the text (an empty
    struct gives `()`). A name in both is one register, read and then
    written (the same size in both). Another output never shares a
    register with an input, so the text may write it before it reads
    them.
  - `changes` is a literal of the other registers the text changes,
    `.{ .rcx = true, .r11 = true }`. A `ymm` or `zmm` register is listed
    by the name of its low part, `xmm16` to `xmm31` included, which only
    AVX-512 has and no operand can be in. By default the text may read and
    write any memory, and the compiler keeps nothing in registers across
    it that it would need from memory; `.memory = false` says it touches
    none, which lets the compiler keep values in registers around it.
  - The flags always count as changed, and the text always runs where it
    is written, even when no output is used.

  The stack and frame pointers can't be operands or changed (on Arm, `r7`
  and `r11` too). On x86-64 outside a kernel built with `-mno-red-zone`, the
  128 bytes below the stack pointer may hold the procedure's values, so text
  that pushes must not be used there, and what it pushes isn't counted by
  `nox stack` or `stack_need`, which measure the frames the compiler makes.
  Nothing checks what the text does: a register it changes that isn't
  listed, memory it writes with `.memory = false`, a stack it leaves
  unbalanced break the program (`nox audit` lists every use). Not on
  WebAssembly. In machine code (`--backend native`, x86-64) the compiler's
  own assembler writes the text into the procedure: the general
  instructions, a kernel's (`in`, `out`, `cli`, `rdmsr`, `lgdt`, moves of
  control registers...), most of SSE's up to SSE4.2, those of AES, SHA and
  `pclmulqdq`, and those of AVX, AVX2, FMA, F16C and AVX-512 (F, BW, DQ and
  VL); text with others, with data, or that takes the address of its own
  labels leaves its procedure to the C compiler. Rust's `asm!` and Zig's `asm` do the same with their own
  syntax: this one names registers by struct fields. std's Linux system
  calls are written with it (`std.os.linux.syscall(n, (a, b))`, the text
  of each CPU).
- `gpu.wgsl(text)` and `gpu.wgsl(text, inputs, Outputs)`: the same for
  WGSL in GPU code (see GPU kernels).
- `read_file(path: str) -> str`: the contents of a file, read at compile
  time, relative to the file that calls it. Like a string literal, the
  result is a `str` (`data&` is a `*str`, and it converts to `[N]u8`; a
  file that isn't UTF-8 gives a `[]u8`), so
  text can live in its own file: `HELP := builtin.read_file("help.txt");`.
- `Field`, `Variant`: the types of the items of `T.fields` and `T.variants`.
- `Format`, `write_format(f, ctx, write)`, `format`: format strings at run time (below).
- `panic_exit_code()`: the exit code of a panic (134, `grammar/backend.json`).
- `trap()`: a trap instruction.
- `set_runtime_safety(enabled: bool)`: runtime checks on or off for the rest
  of the block, or, at a file's top level, in the whole file (see Runtime
  safety).
- `optimize_mode()`, `target_os()`, `target_arch()`, `target_endian()`,
  `target_cpu()`: what `builtin.mode` and `builtin.target` are made of.

Format specifiers after `#` (f-strings), in Python's order:
`[<|^|>][+][0][width][_][.precision][type][#]`. `<` `^` `>` align left,
center, right (numbers go right, the rest left); `+` signs positive numbers
too; `0` pads numbers with zeros; `_` separates digit groups (`1_234_567`,
by 4 in hex, binary and octal: `7fff_ffff`). The type is one of
`d x X b o c e f g a A s ? p`: `s` prints bytes (`*[]u8`, `[N]u8`) as text; `a`/`A` writes a float in hexadecimal, exactly
(`0x1.8p+0`, C's `%a`); `x`/`b`/`o` with a width are zero padded and print
negative numbers with a sign (`-2a`); `c` prints an integer as a character
(a `char` prints as one without it);
`?` quotes strings and characters; a trailing `#` adds the `0x` / `0b` / `0o` prefix.
`f"{n#^+9.2f}"` is Python's `f"{n:^+9.2f}"`.
What a value prints: a slice prints what it points to (a `*str` its text,
`[1, 2]` for a `*[]i32`, `[104, 105]` for a `*[]u8`: bytes are numbers
unless `#s` asks for their text, with U+FFFD for bytes that aren't UTF-8,
as it does of a `[N]u8` and a pointer to one), and `{text*}` prints the
same as `{text}`; other pointers print their address. A `c.str` prints
its text.

### Format strings at run time

An f-string with values known only at run time is a `Format`
(`builtin.Format`, also in `std` and the prelude): a formatting procedure
the compiler writes for that f-string, and the values it prints. The
parts known at compile time are formatted by the compiler. Nothing is
built until something receives the format and writes it out, straight into
its own output: `println(f"...")` and `w.print(f"...")` into a writer's
buffer, `s.print(a, f"...")` into a `String`, `f"...".allocate(a)`
into new memory, `f"...".write_to(buf mut&)` into a buffer, and
`f"...".len()` nowhere (it counts). An f-string allocates nothing.

A `Format` points to the values it prints, in the frame of the procedure
that wrote it, so it is passed down and never kept: a variable, a global,
a field, an element or a return value can't hold one (a compile error).
A parameter can, and passes it on (`f"[{label}] {f}"` formats `f` inside
another format). A `str` value converts to a `Format`, so a procedure
taking a `Format` takes plain strings too (`panic("...")`, `panic(text*)`
for `text: *str`: the pointer is dereferenced explicitly); a `Format`
doesn't convert to a string. `builtin.write_format(f, ctx, write)` is what runs
one: it calls `write(ctx, bytes)` with the text, piece by piece, and stops
at the first `false`.

The formatting is Nox code, `builtin.format` (lib/builtin/format.nox):
each `{value#spec}` is a call of `format.write(T, b, value, spec)`, which
writes numbers itself (floats up to `f64` in their shortest exact text,
Ryu, or with a precision rounded exactly from the stored value, half to
even, as glibc does: `{2.675#.2}` is `2.67`, since 2.675 is stored as
2.67499999...; `f80` and `f128` with exact big-integer arithmetic,
lib/builtin/wide.nox), and
structs, unions, tuples, arrays, slices and optionals by looking at their
type (`T.fields`, `T.variants`).

A type prints its own way only when asked: a method returns
`Format.from(self, write&)`, a `Format` made of a pointer to the value and
a `proc(value: *T, out: *mut Formatter)` (`out.write(bytes)`,
`out.print(f"...")`), and `f"{p&.fmt()}"` uses it. Nothing calls such a
method on its own (`f"{p}"` prints the fields), and the procedure runs
only when the receiving procedure writes the text, like any `Format`. A
procedure may return a `Format` only from `Format.from`, and not one
pointing at its own locals (a compile error). A value that fits in a
pointer (8 bytes on 64-bit targets, 4 on 32-bit) can be given itself
instead of its address, `Format.from(k, write&)`: the `Format` holds a
copy in place of the pointer (it stays two words, with no allocation),
so it can be returned whatever `k` is, and `write` still receives a
pointer, to that copy. `write` must then be a procedure known at
compile time (`write&`, not a variable).

## Precise rules

What a second compiler has to reproduce, written down from what `nox`
does. The tests in `tests/lang/rules.nox` pin each rule.

### Types of untyped locals

1. `x := 0` and `x := 1.5` (and `x:;` assigned a number first, and
   `a := [1, 2]`'s elements) give `x` a placeholder of the integer or
   float family. Locals initialized from each other (`y := x`), or
   swapped (`(x, y) = (y, x)`), share one placeholder.
2. Its uses decide its type, and they must all agree (Rust's rule): a
   typed variable it is assigned to or from, a parameter, an index
   (`usize`), the other operand of an arithmetic or comparison operator,
   a `return`, an optional of that type. A use as another number type is
   an error, not a widening, whatever the order of the uses:
   `x := 0; a: u8 = x; b: i64 = x;` is an error (give `x` a type, or
   write `i64.from(x)`). Compile-time values (`x + 1`) adapt to `x`.
3. A placeholder never meets the other family: `x := 1; y: f64 = x;` is an
   error (an integer local isn't a float), like `n := 2.0; i := 3; n * i`.
4. Nothing binding it: integers are `i32`, floats `f64`, characters (`x := 'a'`)
   `char`. The initializer
   must fit that type (`x := 1 << 40` is an error).
5. The type is the procedure's, not the line's: `x.type` before the use
   that binds `x` already gives the bound type.
6. A local that nothing changes has a known value, but its uses still
   decide its one type: `n := 1; a: u8 = n; b: u32 = n;` is an error
   there too (a constant, `N := 1`, is untyped and fits both).

### Implicit conversions

A value converts to another type implicitly only when no value is lost.

| From | To | When |
|---|---|---|
| untyped integer, or an integer known at compile time | any integer type | the value fits, else an error naming the range. The operands of an operator only convert this way when untyped: a typed one keeps its type |
| untyped integer, or an integer known at compile time | a float type | the type holds the value exactly (`x: f32 = 16777217` is an error; `f32.from(16777217)` rounds) |
| untyped float known at compile time | a float type | always; rounded to the type (`x: f32 = 16777217.0` is 16777216), too large is an error |
| untyped float known at compile time | an integer type | the value is a whole number that fits (`a + 1.0` with `a: i32` is an `i32`) |
| integer `S` | integer `T` | same signedness and at least as many bits, or unsigned into a signed type with more bits. C's types count with the sizes C guarantees on every target (`c.int`: 16 to 32 bits); `c.char` only to itself |
| integer `S` | float `F` | every value of `S` is exact in `F` (`u24`, `i25` into `f32`; `u32` into `f64`; never `i64` into `f64`) |
| float | wider or equal float | always; never narrower (`f64` to `f32` needs `f32.from(x)`) |
| `T` | `?T` | wraps it; `null` into any `?T` |
| `null` | a union with a variant of optional type | into that variant (`ok` first) |
| `T` | `union` (not `union.raw`) | the variant whose payload type is exactly `T`; else the one variants it converts to. Several: `ok` wins, else an error asking for `.{ .name = v }`. A union value goes into the variant holding exactly its type, else into the one holding an optional of it (`ok: ?U` wins), never into a variant of a nested union |
| `.name` | a union | the variant without payload of that name, or the one variant whose payload union has it (`.out_of_memory` into `Result(AllocError, T)`) |
| `*[N]T` | `*[]T`, `[*]T` | always (a slice of the whole array, a many-item pointer to its first element) |
| `*T` | `[*]T` | always |
| `*mut T` | `*T` | always; never the other way, and `volatile` is never lost |
| `*str`, `*mut str` | `*[]u8` | always (text is bytes); never to `*mut []u8`, and bytes become text only explicitly ([Text and bytes](#text-and-bytes)) |
| `*align(N) T` | `*align(M) T` | `M <= N`: alignment is lost implicitly, never gained |
| `*(*mut T)` | `*(*T)` | the outer pointer isn't `mut` (one level only) |
| `(a, b)` tuple | `[2]T` | each element converts |
| `?*mut T` | `?*T` | always, as for the pointers themselves |
| `G(..., *mut T, ...)` | `G(..., *T, ...)` | two instances of one generic type (`Result(E, *mut T)` to `Result(E, *T)`, a user's `Pair(*mut A, B)` to `Pair(*A, B)`) whose only difference is pointers held by value losing `mut`, in fields, payloads, optionals, tuples and arrays: the same bits, nothing is called. A parameter that no field shows counts too: a `Length(.feet)` is no `Length(.metres)`. Never when the type changes behind a `*mut` (`List(*mut T)` keeps its items behind `*mut []T`: a `List(*T)` copy could store a read-only pointer there that the original reads as mutable) |
| `str` (a literal, `T.name`, a compile-time f-string, `text*`) | `Format` | always: a `Format` that writes the string. Never a `*str` itself: `text*` |
| a string literal (or a `str` known at compile time) | `c.str` | it has no 0 byte inside; it is then stored with a 0 after it |
| a character literal | `char`, an integer type | always, and when its number fits; never the other way: a number isn't a `char` ([Characters](#characters)) |
| `Ended(T, s)` | `[*]T` | always (the items, without the promise of an end) |
| a number known at compile time | `NonZero(T)`, `NonMax(T)`, `NonNan(T)` | it converts to `T` and isn't the value the type goes without; other values need `X.from(v)` or `X.new(v)` |
| `Never` (`return`, `std.panic`, ...) | anything | always |

Nothing converts to a pointer by taking an address: literals are values
and their pointers are written out, `"..."&`, `f"..."&` (an f-string known
at compile time), `[]&` (an empty slice), `.{ ... }&`.

**Common type** (Zig's peer types), for array literal elements and
`a if c else b`: untyped numbers take the other side's type, and where
all are untyped, what the value is used for decides, as for a local
(`s * (1.0 if c else 2.0)` is an `f32` when `s` is, and so is
`x: f32 = [0.0, 1.5][k]`); a literal without a type (`[0.0, 1.0]`,
`.{ .x = 1 }`, `.red`) takes the other side's type when it can; two integer
types meet in the one the other widens to (a compile-time value adopts
the other's type when it fits); two floats in the wider; an integer and a
float in the float when every value of the integer fits it; `null` and
`T` in `?T`; pointers to arrays of one element type and different
lengths in a slice pointer (`*[2]T` and `*mut [3]T` in `*[]T`, `*mut []T`
when both are `mut`; not optional ones, `?*[2]T` doesn't convert to `?*[]T`); two
pointers in the one the other converts to implicitly (`*mut T` and `*T` in
`*T`, `*[4]T` and `*[]T` in `*[]T`). Anything else is an error. A condition known at compile time picks its branch
before types meet: `a if true else b` has `a`'s type.

`x? orelse y` (and `x orelse y` on a result) has the expected type where
there is one (`z: u32 = a? orelse b`), else the common type of the payload
and `y`, as above: `a: ?u8` and `b: u16` give a `u16`. A payload that is
an optional itself stays one with `null`: `r.ok orelse null` of a
`Result(E, ?T)` is a `?T`.
Arithmetic and comparison operands use the integer rule above; there is
no implicit conversion between `u8` and `i8`, even for values known at
compile time (`a: i8 = 64; b: u8 = 64; a + b` is an error either way
round). Only untyped values (literals, untyped constants) adapt to the
other operand.

### Members and methods

`x.name` looks, in order:

1. a field of `x`'s struct or `union.raw`, its own first, then those of
   its `using` fields (a declaration attached to a struct can't have the name of
   one of its fields: an error at the declaration, as in Zig);
2. a method of the receiver's type: for `x` of type `T`, `*T` or `**T`,
   the candidates are `T`'s own type first, then what it points to, then
   what that points to. First a declaration attached to a candidate
   (`T.member := ...`; for a builtin type, its extensions visible in this
   scope), trying each in that order; then a generic method (`with T:
   type` blocks whose guard holds), again for each in order. So
   `l mut&.hash()` with `Lexer.hash := ...` calls it, not the `hash` that
   std makes for every type, which `*mut Lexer` would also match.

On a type (`T.name`): an attached declaration, then a generic method, then
a builtin property (`size`, `align`, `name`, `min`, ...), then a variant. So
`Kind.size` is the size of `Kind` in bytes also when `Kind` has a variant
`size`: write that one `.size` where the union is known
(`k: Kind = .size`), else `Kind{ .size }`.

### Numbers known at compile time

- Integers are unbounded while untyped (`1 << 100` is a value); a typed
  one must stay within its type at each step (`comptime_overflow` is an
  error, not a wrap).
- Floats are rounded at each step: untyped ones to `f128` (113 bits of
  precision, exponent to 16383), typed ones to their type, round to
  nearest, ties to even. `(1.0 + 2^-113) - 1.0` is `0.0`. A literal is
  rounded once, to `f128`, when it is read. `%` on floats is C's `fmod`.
  Zeros keep their sign as at run time: `-0.0` is negative zero, and so
  are `0.0 * -1.0` and an `f64` constant `-1e-400` (too small: it rounds
  to zero).
- Division by zero and overflow of a typed value are compile errors.

### Layout

- `struct { }`: fields sorted by alignment, largest first; equal
  alignments keep the declaration order. `struct.ordered`: declaration
  order with C's padding. `struct.packed`: bits in declaration order,
  first field in the lowest bits.
- A union is `{ tag, payload }` (the tag first, then the largest
  payload). The tag is the smallest unsigned integer holding every
  variant's number (`u8` up to 256 variants); `union.tag(T)` and
  `union.open(T)` set its type. Tags count from 0 in declaration order unless given.
- `?T` is `{ value: T, has: bool }`; `?*T`, `?[*]T`, `?*[]T` and `?*proc`
  are the pointer (a slice's pointer), `null` being 0.
- Niches: a *niche* is a run of bit patterns a type never holds: 0 in a
  pointer (`*T`, `[*]T`, `*proc`, and a slice's pointer, which is never
  null either: an empty slice points to any aligned address, as in Rust and
  Zig, `std.mem.empty(T)`), 2 to 255 in a `bool`, the values above the range of an odd-width
  integer in its storage (128 to 255 for a `u7` in a byte), the tag values
  no variant uses, the `has` byte of a `?T` that has no niche of its own.
  A struct, tuple or array has the niche of one field (the one with the
  most values; an array its first element's), never of a field whose
  default is `undefined` (`buf: [64]u8 = undefined`: nothing writes its
  bytes until the program does); a `struct.packed`, a `union.raw` and
  floats have none. `NonZero(T)` has 0, `NonMax(T)`
  `T.max`, `NonNan(T)` the NaNs with the sign bit clear, a `char` the
  numbers from 110000 (hexadecimal) up, `Ended(T, s)` 0
  (a pointer).
- When `T` has a niche, `?T` is `T`'s size and `null` is the niche's first
  value: `?bool`, `??bool` and `?union { a:, b: }` are 1 byte,
  `?struct { p: *u8, n: u32 }` is the struct's size.
- A union stores its tag in the niche of its largest payload (of those
  as large, the one with the most niche values) when the niche has a
  value for every other variant and each other payload fits beside the
  niche (right after it, or else before it, and aligned no more than the
  largest payload), but not where a `struct.ordered` in the largest
  payload has padding, which C code needn't copy. It is then the largest
  payload's size:
  `union { some: bool, none: }` and `Result(E)` for a payload-less error
  union `E` are 1 byte, `Result(E, struct { n: u32, on: bool })` is 8.
  `Result(E, bool)` stays 2 bytes, as in Rust: the error's byte can't
  share the `bool`'s. `union.tag(T)` keeps its tag.
- A value whose bytes hold a niche pattern without being the null or the
  variant it stands for (an odd-width integer out of its range, a `bool`
  that isn't 0 or 1, written through a pointer cast) is undefined
  behaviour.
- Sizes and alignments of C's types come from the target's C compiler.

- `Vec(N, T)` is N items in a row, aligned to its size (at most 16
  bytes); a `Vec(N, bool)` holds a byte per item, 0 or -1 (all bits set).

### Errors

`check` reports every error of a file, sorted by file, line and column;
warnings come first. `build`, `run`, `test` and `c` stop at the first
error the compiler meets; which one, when there are several, isn't
specified. Each error is one
line `file:line:col: error: message`, then the source line, a caret, and
`note:` lines. Tests compare the first line only (`tests/run.nox`).

### SIMD vectors

`Vec(N, T)` (in the prelude, from `builtin`) is a vector of N items, 1 to
256, in the processor's vector registers where it has them. It is stored in
the next power of two of lanes, as in Zig: a `Vec(3, f32)` takes 16 bytes,
aligned to 16. The lanes past N are padding that nothing reads as items:
comparisons, reductions, printing, conversions and `store` see N items.

- Arithmetic, bitwise and shift operators work item by item, on two
  vectors of the same type or a vector and an untyped number, a value of
  exactly the item type or an array literal (repeated: `v * 2`,
  `v * scale` with `scale: f32` for a `Vec(N, f32)`, `v + [1, 2, 3, 4]`;
  another type is an error, `f32.from(x)` converts it). Integer `+ - * / % << >>`
  and unary `-` are checked per item in debug and safe builds (the panics
  of single numbers); floats take `+ - * /`. `op=` works the same.
- `== != < <= > >=` give a mask, `Vec(N, bool)`; masks take `and`, `or`
  and `!`. A mask isn't a `bool`: `if a == b` is an error.
- What a mask says is asked with `.all()`, `.any()`, `.count()` (how many
  items are true, a `usize`) and `.first()` (which is the first that is, a
  `?usize`: null if none is).
- `mask.select(x, y)` chooses item by item: a vector of the items of `x`
  where the mask is true and of `y` where it isn't. Both are made first, as
  the arguments of any call are. They have the same type, of as many items
  as the mask; one of them may be a single value or an array literal
  (`(v < 0).select(0, v)`). In a kernel it is WGSL's `select`, which takes
  the two the other way around.
- `mask.pack(v)` is a vector of the items of `v` that the mask chooses, at
  the front and in their order, and zeros after them. So a loop keeps what a
  comparison holds for, many at a time and without a question for each:
  `(v < p).pack(v).store(out[n..n + V.len])`, then `n += (v < p).count()`
  (what is stored after those is written over by the next). `v` is a vector of
  as many numbers as the mask has items.
- `Vec(2, f32){ x, y }` writes one out where nothing gives its type (else
  `[x, y]` does); `Vec(N, T).splat(x)`; `Vec(N, T).from(x)` from an array `[N]T`, a slice
  `*[]T` of exactly N items (checked), or a vector of N other items (each
  converted as `T.from` would, checked); `([N]T).from(v)`;
  `v.store(dst)` into a `*mut []T` of N items (checked).
- `v.x`, `v.y`, `v.z`, `v.w` are items 0 to 3 (an error past N), read and
  written like `v[0]`. `v.shuffle([2, 0, 1])` is a new vector of the
  items at those indices, known at compile time (any number of them,
  repeats allowed: `v.shuffle([0, 1])` is a `Vec(2, T)`); `v` is read once.
  The array may be worked out: with `from_last := proc(N: compl usize) ->
  [N]usize { ... }`, `v.shuffle(from_last(N))` is right for each `N` that a
  generic procedure is for, such as `cpu.On(L).lanes(u8)`.
- `v[i]` (bounds-checked; mask items are read-only), `v.len`, `V.len`,
  `V.child`, `V.kind == .vector`; `.sum()`, `.min()`, `.max()`. An array
  literal converts implicitly. Constants may be vectors; arithmetic on
  them happens at run time.

#### Procedures for newer processors

A program runs on every processor of its kind, so its code uses only what
all of them have: vectors of 16 bytes on x86-64. A procedure that takes a
proof from `std.cpu` is compiled for the processors that it proves:

```nox
cpu := std.cpu;

with L: compl cpu.Level {
    sum_on := proc(_on: cpu.On(L), x: *[]f32) -> f32 {
        V := Vec(cpu.On(L).lanes(f32), f32);        // 4, 8 or 16 items
        total := V.splat(0);
        i: usize = 0;
        while i + V.len <= x.len {
            total += V.from(x[i..i + V.len]);
            i += V.len;
        }
        rest: f32 = 0;
        for v: in x[i..] { rest += v* }
        return total.sum() + rest;
    };
}

sum := proc(x: *[]f32) -> f32 {
    switch cpu.best() {
        .common => on: do { return sum_on(on, x) }
        .avx2 => on: do { return sum_on(on, x) }
        .avx512 => on: do { return sum_on(on, x) }
    }
};
```

- `cpu.best()` asks the processor, once, and gives the proof of the highest
  level it has. `cpu.on(.avx2)` gives one level's or null, `cpu.common` is
  there always, and `cpu.all()` has every one there is, for tests.
- Only `std.cpu` makes a proof: `cpu.On(.avx2){ }` written elsewhere is an
  error, and a proof of one level isn't one of another. So such a procedure
  never runs where it can't. The proof takes no room.
- What the procedure calls by name, and what that calls, is compiled for
  the level too: a second copy, if the rest of the program calls it as well.
  A call through a pointer goes to the procedure the pointer was taken of.
- The level changes how fast the code is, not what it computes: a `Vec` of
  as many items gives the same bits. With `lanes`, though, the number of
  items differs, and with it the order a sum of floats is made in.
- Loops over slices gain from it as `Vec`s do: in an optimized build such a
  procedure does twice as many turns at once for `.avx2`, and four times as
  many for `.avx512`.
- `std.math.fma` and `std.math.vec.fma` are one instruction for `.avx2` and
  `.avx512`. The common copy computes the same bits without it, some 50
  times slower. Where a sum may differ in its last bits between processors,
  `builtin.has_fma()` chooses: `math.vec.fma(a, b, t) if builtin.has_fma()
  else a * b + t`. The compiler never makes an `fma` of a product and a sum
  by itself.
- `std.math.floor`, `ceil`, `trunc`, `round` and `round_even`, and those of
  `std.math.vec`, are an instruction there too, and the same bits elsewhere.
- Builds for Linux, Windows and macOS on x86-64 make levels so far, by Nox
  itself and through C. In others `best()` gives `.common`, so the program is
  right there too. On macOS it gives `.avx2` at most: the system doesn't tell
  a program about AVX-512 before the program has used it. (Through C for
  Windows such a procedure is as fast as the common copy, but for `fma` and
  what makes floats whole: GCC doesn't align the stack there for longer
  vectors.)

### Sentinels and niche types

`Ended`, `NonZero`, `NonMax` and `NonNan` (in the prelude, from
`builtin`) are types the compiler knows; what they do beyond being types
is Nox code in `lib/builtin.nox`.

- `Ended(T, s)`: a pointer to items of type `T`, read-only, followed by
  one equal to `s`. `T` is an integer type of up to 64 bits and `s` one of
  its values (`Ended(u16, 0)`, `Ended(i16, -1)`), or an optional pointer
  type and `null` (`Ended(?c.str, null)`, like `argv`). In C it is a
  `const T *`; `?Ended(T, s)` is the same pointer, null being NULL.
  - It converts to `[*]T` by itself (the items, without the promise of an
    end); `p.ptr` is that `[*]T`, to index it (`p.ptr[i]*`).
    `P.sentinel` is `s`, `P.child` is `T`.
  - `p.len()` counts the items before the sentinel, `p.items()` is them as
    a `*[]T`, `P.within(items)` is a slice's items up to its first
    sentinel, or null when it has none (checked), and `P.from(raw)` takes
    a `[*]T` on trust: reading it runs until the sentinel, so `nox audit`
    lists it.
  - Comparing two compares the addresses (`==`, `!=`).
- `NonZero(T)` and `NonMax(T)` (`T` an integer type of up to 64 bits) are
  never 0 and never `T.max`; `NonNan(T)` (`f32` or `f64`) is never NaN, so
  its values are ordered. Each is its number, of `T`'s size and C type,
  and gives its missing value to null: `?NonZero(u32)` is 4 bytes,
  `?NonMax(usize)` an optional index where 0 is a valid one.
  - A constant converts where it is allowed (`id: NonZero(u32) = 7;`, an
    error for 0). Any other value goes through `X.from(v)`, checked as
    `u8.from(x)` is (a panic, `value is 0, which 'NonZero(u32)' never
    is`, in debug and safe builds), or `X.new(v)`, null instead.
  - `x.get()` and `T.from(x)` are the number (`X.child` is `T`). They
    compare with `==` and `<` and the rest, and do no arithmetic.
  - Bits holding the missing value (written through a pointer cast, or by
    `X.from` in a fast build) are undefined behaviour, as for other
    niches.
