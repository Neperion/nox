# Friction log

Writing the compiler in Nox is also a test of the language. Every place
where Nox made the code longer, stranger or more fragile than it should
be is written down here, next to what other languages do, so that the
feature can be questioned. So are the places where Nox made something
come out well, so that they are kept. The trap to avoid is cleverness: a
trick that only works with a comment is friction, not a solution.

Each entry: what we wanted to write, what Nox needed instead, other
languages, and a verdict (bug, missing feature, deliberate cost, or
open). Open entries are brought to a decision in batches.

## Open

None at the moment.

## Settled

### 18. `os := builtin.target.os;` turns the test into a run-time one

`std.os.exe_path` (phase 5) started as `os := builtin.target.os; if os
== .windows { n := GetModuleFileNameA(...); ... }`. A local is a
variable, so the condition is a run-time one and both branches are
compiled: on Linux the Windows `extern` stays referenced and the build
fails at link time, "cannot find -lkernel32", far from the cause.
Writing `builtin.target.os` in every test works (the procedure now does).
`std.os.open_flags` keeps the local and gets away with it because its
branches only hold constants. Zig: `const os = builtin.os.tag;` is a
constant known at compile time, so the dead branch is dropped; Rust has
`cfg!`/`#[cfg]`; Go has build tags. Options: (a) a local that is never
assigned again and whose value is known at compile time counts as known
(as Zig's `const`); (b) a warning when a branch's code can't link for
the target only because its test went through a variable; (c) leave it.
Proposal: (a), which also covers `n := T.size;` used in an array type.
Settled (2026-12-10, by the person: (a), "making sure it cannot be
reassigned in some weird ways"): a local whose initial value is known
is known wherever it is read when nothing in the procedure assigns it,
takes its address (`&` too, since `unconst` could write through it),
assigns it from a `for` or `=>`, or switches on it by reference; nested
procedures and `defer`s count. Its type rules don't change. Run-time
tests that relied on such locals (panics, conversion errors) now take
their values as parameters. Found on the way and fixed: a `??T` holding
a null `?T` compared equal to `null` when known, `T.bitcast` to an array
kept the float's value, `%` on known floats and a known `-0.0` weren't
handled, a known value converted to `f32` wasn't rounded to it, and
`f"{n}".allocate(a)` failed once `n` was known (an f-string's methods
are now a `Format`'s either way). Stage 1 only (stage 0 is frozen).
Follow-up (2026-12-16, an outside review): the error for such a local
used where a value must be known (an array length, a type function's
argument) names where the procedure changes it (`'n' is changed or
pointed to in this procedure (at line 8:14)`). A target test through a
local that is changed later still fails only at link time; the
reference's rule says why.

### 19. A variant named `tag` hid `u.tag`

compiler/typed.nox's expression kinds had a variant `tag` (`u.tag` as a
typed expression), and `std.fmt`'s generic `tag_name` reads `u.tag`: on
that union it read the variant's payload instead of the tag, and the
build crashed far from the cause. Fields and declarations named `size`,
`name`, `bitcast` or `from` hid builtin members the same way (`T.size`).
Zig has the same shape (`@"type"`), Rust keeps builtins out of the
member namespace. Settled (2026-12-10, by the person, as for `@"type"`):
the builtin members are bindings (lib/builtin.nox declares them, by
kind) and a binding is never declared twice, so a declaration or variant
named like a member its type already has is an error; quoted
(`@"tag"`), it is your own, and `u.tag` stays the builtin. The names by
kind are listed in language.md; a struct field only clashes with `type`.

Revised 2026-12-11 (by the person, after a check of builtin-name
shadowing): the rule left unions far more restricted than structs (13
variant names barred: `size`, `name`, `kind`, `tag`, ...). Variants are
now never members of the union type (`Level.mid` and `U.circle{ ... }`
are gone: `.mid` where the type is known, `U{ .circle = ... }`), and the
tag moved to the type (`U.tag_of(u)`, `var.active(u)` in reflection), so
fields and variants alike can have any name but `type`. Attached
declarations keep the rule. The same check settled `@"..."` as in Zig: a
quoted builtin name (`@"i32"`) is a name of its own, and `i32` always the
builtin type.

### 17. `if a and x => v: { }` isn't allowed

The checker's `T.from` handles an integer target only when the value is
a pointer: `if is_scalar_pointer(s) and t*.kind.int => ti: { ... }` is
an error ("a binding with `name:` is only valid in an `if`/`while`
condition"): a declaring `=>` must be the whole condition. The code
nests instead, `if t*.kind.int => ti: { if is_scalar_pointer(s) { ...
} }`, which reads backwards and gets one level deeper each time.
Rust 2024 has let chains (`if a && let Some(v) = x { }`), Swift
`if a, let v = x { }`, C# and Kotlin smart casts in `&&` chains; Zig
needs the nesting, as Nox does now. Question: should a declaring `=>`
be allowed as a term of an `and` chain in an `if` or `while` condition
(names bound in the body only, and in the terms after it; never under
`or` or `!`), or is the nesting fine?
Settled (2026-12-08): allowed. A declaring `=>` can be a term of an `and`
chain in an `if` or `while` condition; its name is visible in the terms
after it and in the body, never in `else`, and it stays an error under
`or` or `!`. Stage 0 tests the terms one inside the other; the typed form
keeps them as a list of tests (`Cond`). The nesting in the checker is
gone.

### 16. A union value doesn't convert to `Result(E, ?U)`

The checker's statement procedures return `Result(CheckError, ?Stmt)`
(null: the statement declared a constant and leaves nothing to run).
`return Stmt{ .expr = value };` is an error, so the code wraps it in a
helper, `some := proc(s: Stmt) -> ?Stmt { return s; }`, and writes
`return some(Stmt{ ... });`. The same `return` works for a struct, a
pointer or an `i32`: those convert to `?T` and then into the `ok`
variant. A union converts to `?Stmt` but not on into `ok`, because of the rule that a union value goes
only into the variant holding exactly its type (`os.Error` into
`Result(os.Error, T)`), never deeper; no variant holds `Stmt`, `ok`
holds `?Stmt`. The rule is there so that a union doesn't slip into a
variant of a nested union (an `AllocError` into `.alloc` of a
`CheckError` payload). Zig coerces `T` to `?T` to `E!?T` for any `T`;
Rust needs `Ok(Some(x))` for everything. Question: should "never deeper"
mean only "never into a variant of a nested union", so that a union
value also goes into an `ok: ?U` variant (the steps a struct takes), or
is the helper an acceptable cost for a rare shape?
Settled (2026-12-08): unions convert like structs. A union value goes
into the variant holding exactly its type, else into the one holding an
optional of it (`ok` wins); never into a variant of a nested union. The
helper is gone.

### 14. `return f()` when `f`'s error converts into mine

The layout code returns `Result(LayoutError, *mut []Member)`, where
`LayoutError` has an `alloc: AllocError` variant, and builds its result
with `list.to_owned_slice(a)`, a `Result(AllocError, *mut []Member)`.
`return list.to_owned_slice(a);` is an error; it has to be
`return try list.to_owned_slice(a);`, which unwraps and wraps again. `try`
already converts the error one level deeper (into `.alloc`), so the
conversion exists; only the plain `return` doesn't use it. Zig coerces
an error union into one with a superset of its errors (`return f();`
works); Rust needs `?` and `Ok` (`Ok(f()?)`) or `.map_err(Into::into)`;
Swift's typed throws need `try` too. Question: should a `Result(E1, T)`
convert to `Result(E2, T)` when `try` would convert `E1` into `E2` (the
same rules: the variant holding exactly `E1`, or variant by variant), or
is `return try` the honest spelling, since it says that the error comes
from elsewhere? Entry 13 settled the same question for `mut` only.
Settled (2026-12-08): keep `return try f()`. The conversion is `try`'s
job, it costs one visible word, and entry 13 keeps implicit conversions
between instances of a generic to `mut` alone.

### 15. Keywords as field and variant names

compiler/types.nox describes types with a union whose natural variant
names are keywords (`struct`, `union`, `proc`, `null`, `type`) and a
pointer kind whose natural fields are `mut`, `volatile` and `align`.
`@"struct"` and `@"proc"` work for variants and fields (as Zig's
`@"type"`, Rust's `r#type`), and plain renames read better for fields
(`is_mut`, `alignment`). Only `type` can't be a name at all, since
`x.type` is the type of `x` (language.md); the variant is `typetype`, as
stage 0's kind. Verdict: a deliberate cost for the keywords; `type`
changed. Settled (2026-12-08): a quoted identifier only names a binding,
never a keyword or a builtin member, so `@"type"` names fields,
variants and attached declarations, and `x.@"type"` is that member while
`x.type` stays the type of `x` (as in Zig). The `Member` node of both
parsers records `quoted`.

### 13. `Result(E, *mut T)` doesn't convert to `Result(E, *T)`

The formatter returns its text as `Result(FormatError, *str)`, built by
`f"...".allocate(a)`, which gives `Result(AllocError, *mut []u8)`.
`return x.allocate(a);` is an error: a `*mut` converts to a `*` and an
`?*mut T` to an `?*T`, but a `Result` doesn't convert when only its
payload would. The code says `return try x.allocate(a);` instead, which
unwraps and wraps again. Zig coerces an error
union whose payload coerces (`![]u8` to `![]const u8`), as Nox already
does for optionals; Rust doesn't (`.map(|x| &*x)`). Question: should a
`Result` (and any union whose payloads all convert) convert like an
optional does, at least for the safe `*mut` to `*` direction, or is
`return try` clear enough?
Settled (2026-12-08): a general rule, not one for `Result`: two
instances of one generic type convert when the only difference is
pointers held by value losing `mut` (fields, payloads, optionals, tuples,
arrays). Never behind a `*mut`: `List(*mut T)` to `List(*T)` stays an
error, since the copy shares the items and could store a read-only
pointer that the original reads as mutable (the hole of Java's arrays
and C's `char **` to `const char **`). The formatter's `return try` is
gone.

### 10. No closures: procedure literals can't use locals

Stage 0's parser passes small lambdas to its helpers:
`self.parse_list(')', lambda: self.parse_expr(0))`,
`self.with_flags(lambda: self.parse_expr(P_DECL + 1), no_struct=True)`.
Nox has procedure literals whose types come from where they go,
`p.with_flags(Node, .{ .no_struct = true }, proc(p:) -> { return
p.expr(P_DECL + 1); })` (also when declared:
`half: proc(i32) -> i32 = proc(x:) -> { ... }`, fixed in stage 0 while
writing this), but they capture nothing: what they use must be a
parameter, a global or a constant. In the parser that was enough (the
powers are constants); procedures that are real units (`switch_arms`,
`struct_field`) stay named. Zig has no closures either (a function plus
a context struct), Odin has literals without captures, Swift's closures
are non-escaping by default (context on the stack), Kotlin inlines
lambdas, C++'s `[&]` lambdas dangle when stored. Question: should Nox
get non-escaping closures (captures by reference, so an explicit capture
list to keep address-taking visible; usable only as an argument, never
stored, returned or sent to a thread; `return` and `try` leave the
literal), or stay as Zig and Odin?
Settled (2026-12-08): yes, with captures implicit (by reference is the
compiler's business, as for large parameters). Done in stage 0: a
literal using locals gets their addresses in a struct on the stack,
passed as a hidden argument to it and to every instance it is passed
through; `f&` on it, calling it where its environment doesn't exist (a
thread, a stored pointer) and giving it to a procedure with `noalias`
parameters are errors; `return` and `try` leave the literal; its
assignments don't count for initialization in the enclosing procedure.
Then (user, 2026-12-08): exclusivity at the call, a closure writing a
local can't share a call with a pointer argument into that local.

### 12. A `Format` can't hold a small value

`modifiers(.@"struct")` should give a `Format` that lists the struct
modifiers for an error message. `Format.from(value, write)` holds a
pointer, so a `Keyword` parameter can't be its value (it would dangle:
a compile error), and the parser declares two globals,
`STRUCT: Keyword = .@"struct"`, only to have something to point at.
Rust returns a small struct by value that implements `Display`; Zig's
`std.fmt.Formatter(f)` holds its data by value too. Question: should a
`Format` carry up to 8 bytes of its value inline (still no allocation,
still one write procedure), or is pointing at a global the deliberate
cost, as for the zero-sized types of entry 6?
Settled (2026-12-08): a value that fits in a pointer is held inline,
`Format.from(k, write&)`. The `Format` stays two words (the copy takes
the pointer's place), `write` gets a pointer to the copy and must be
known at compile time; the parser's two globals are gone.

### 11. `(try f())? => v`: `try` and `?` need parentheses

`p.infix(left)` returns `Result(ParseError, ?Node)`: an error, or
maybe a node. The loop reads `if (try p.infix(left, min))? => next: { }`.
Without the parentheses `?` binds first (`try (p.infix(...)?)`), which
is a compile error with a clear message. Zig writes the same thing the
same way, `if (try p.infix(left)) |next|`; Rust's postfix `?` reads left
to right, `if let Some(next) = p.infix(left)? { }`. Question: keep
prefix `try` (one way, Zig's), or consider something postfix?
Settled (2026-12-08): keep prefix `try`, as in Zig.

### 9. `eprintln` is not where `println` is

`println` is in `std` and the prelude, `eprintln` only in `std.io`, so a
usage message is `std.io.eprintln(...)` beside `println(...)`. Since both
names are kept (decided 2026-12-07), they could live in the same places:
`std.eprint`, `std.eprintln` and the prelude. Zig has `std.debug.print`
apart from stdout; Rust has `println!` and `eprintln!` side by side.
Settled (2026-12-08): `std.eprint`, `std.eprintln` and the prelude, next
to `print` and `println`.

### 8. Compile-time code is a value-only subset (stage 0)

Wanted, for the lexer's lookup tables (the keywords and symbols by first
byte), an ordinary procedure run at compile time:
`for s: in SYMBOLS&, i: in 0.. { out[s*.tag_name()[0]*] = ... }`. Stage 0's
interpreter has no pointers: `out mut&`, `for c: in out mut&`, loops over
several items, and anything returning a `*str` (`u.tag_name()`) stop it,
with a note that doesn't say which part. What worked is value style:
`for v: in U.variants { c := v.name[0]; out[c][k] = ...; }`. Zig runs
nearly any code at comptime, pointers into comptime memory included, so
the same procedure serves both times; C++ `constexpr` and Rust `const fn`
grew toward that over years. Question: should the compiler written in
Nox interpret pointer code at compile time (Zig's model), so that "known
at compile time" depends on the values and not on the coding style?
(Stage 0 also leaked a Python traceback here: fixed, it's now an error.)
Settled (2026-12-08): yes, Zig's model, in a later phase: stage 1's
interpreter models memory, so pointers, slices and `tag_name()` work at
compile time; stage 0 stays value-only until then.

### 6. `Format.from` needed a value to point at

`cli.usage(T)` has only a type, but `Format.from(value, write)` takes a
pointer. First written with a pointer to a dummy global and a nested
procedure using `T` (a trick), then as Rust's `impl Display` for a
zero-sized `Usage<T>`: a `Usage(T)` struct with no fields and a `write`
method, plus a `static` only for an address that outlives the call.
Settled (2026-12-08), Zig's rule: a pointer to a zero-sized type has no
bits and no run-time existence, so it can't dangle and may leave a
procedure (`Format.from(Usage(T){ }&, Usage(T).write&)`). Footguns
weighed and closed: such pointers can't be converted to integers or
other pointers, nor given to C (compile errors); every one compares
equal (don't use them as identities); `?*Z` loses its null niche (one
byte); generic code returning `x&` compiles only where `T` is zero-sized
(a per-instance error, as usual). `struct.ordered { }` (C's opaque types)
and `*[0]T` keep real pointers.

### 1. `orelse` takes an expression, not a block

Wanted: unwrap a value, or clean up and return. Nox needs
`if x? => v: { ... } else { cleanup; return ...; }`. Zig:
`x orelse { cleanup; return e; }`; Rust: `let Some(v) = x else { ... };`.
Verdict (2026-12-07): deliberate. Anything longer than one expression is
an `if`-`else`, so the cleanup path is a visible block of its own.

### 2. A run-time `and` kept both branches of a compile-time test

`if !found and f.value_type == bool { f.set(out mut&, true) }` inside
`for f: in T.fields` compiled the body for every field. Zig behaves the
same. Fixed: `x and <false>` and `x or <true>` decide the `if` at compile
time, and `x` still runs (its effects happen as at run time); when the
known operand comes first, short-circuiting already skips the rest.

### 3. An import used only for its methods was "unused"

`mem := import("mem.nox");` brings the methods of slices
(`text.starts_with(p)`), but no name uses `mem`, so the lint flagged it.
Fixed: an import is kept when the file calls a method of that name that
the imported module gives to types it doesn't own. What remains: those
methods exist once any file has imported their module (they are not
scoped to the importing file). To assess.

### 4. `x * (y)`: dereference and call, or multiplication

Not a problem: the parser reads both and the type of `x` decides (no
spacing rule). The entry came from a case that couldn't be reproduced.

### 5. A field hid a method of the same name

`out.write(bytes)` found the field `write`. Rust allows both (separate
namespaces) mainly for getters (`len` field, `len()` method), since it has
no properties. Fixed, as in Zig: a declaration attached to a struct can't
have one of its fields' names (an error at the declaration, also for
`with` blocks, checked on every instance).

### 7. Variadic C calls were not checked against their format

`quadmath_snprintf(buf, 64, "%Qa", 0, x)` compiled; it printed right on
Linux and crashed on Windows. Fixed as far as reasonable: calls of the
printf and scanf families whose format is written at the call (or is
either side of an `if`-`else`) are checked: the number of arguments, and
that each is what its conversion reads (integer sizes, `%L` and `%Q`
floats, pointers). A format passed through a parameter isn't checked.

## Kept

- Reflection over `T.fields` with `f.set`, `f.default` and
  `f.has_default` made `json.parse(T, ...)` and `cli.parse(T, ...)` short
  and checked at compile time.
- Tables built at compile time from the grammar's unions
  (`by_first_byte(g.Keyword)` over `U.variants`) keep the lexer
  table-driven and in step with grammar/lexicon.json; it lexes about 25
  times faster than stage 0's regular expressions (a `fast` build,
  1.2 million tokens in 0.05 s of user time).
- Error unions with `describe()` and `try` converting one level deeper
  keep library errors small (12 bytes) with no allocation.
- Errors as values made the parser's two readings of `x*(...)` (entry 4)
  plain code: both readings run and return a `Result`, and the parser
  compares them; stage 0 catches exceptions for the same thing.
- A dumper generic over `T.fields` and `T.variants` prints the whole
  syntax tree in about 80 lines (`nox ast`, compiler/nox.nox), the same
  text as stage 0's generic dataclass dumper, so the two parsers are
  compared on every file of the repository.
- Interning types is a `HashMap(Kind, Type)` where `Kind` is the union
  describing a type (compiler/types.nox): the hash and the equality come
  from the union's own reflection (pointers by address, slices such as a
  tuple's items by contents), so there's no key type to write and keep in
  step with the kinds, as stage 0's tuple keys are.
- An immutable tree cost little: the few places where stage 0 changes a
  node after building it (a label, `static`, a declaration's value)
  copy the struct and change the copy.
