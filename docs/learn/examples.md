# The example programs, read slowly

The programs in `examples/` are bigger than the tour's snippets: each one
is a complete program that does something. This page says what to look
at in each, in the order worth reading them, and ends each with a few
changes to try. On the website, each heading opens its program in the
playground, so you can try the changes as you read and the original stays
as it is. To run one, `bin/nox run examples/calc.nox`.

All four are run by the test suite, and `wordfreq` has its expected
output checked.

## [`hello.nox`](../../examples/hello.nox): the shape of a program

A dozen lines, and already most of the syntax:

- every declaration is `name := value;`, procedures and types included
  (`Point := struct { ... };`, `main := proc() { ... };`). There is one
  form, so there is one thing to search for;
- `Point.len2 := proc(self: Self) ...` adds a method from outside the
  struct. Methods are declarations that happen to have a dotted name,
  which is why builtin types can get them too;
- `std.println(f"{p} ...")` prints a struct without any formatting code:
  f-strings know how to show every type.

Try: give `y` no default (`y: i32`) and read the error at the literal that
doesn't set it.

## [`list.nox`](../../examples/list.nox): a generic container by hand

The standard library has `List(T)`; this program builds a simpler one from
scratch, to show the machinery:

- `List := proc(T: type) -> type { return struct { ... } }` is the whole
  generics story: a procedure that returns a type runs at compile time,
  and calling it twice with the same `T` gives the same type;
- the `with T: type { ... }` block declares the methods for every `T` at
  once. Inside, `Self` is `List(T)`;
- `this*.elems` spells out every dereference. By convention the receiver
  is `self` when it is a copy (`self: Self`) and `this` when it is a
  pointer (`this: *mut Self`, which may write); the call site says which
  (`list mut&.append(...)`);
- the list stores its allocator. The standard `List` doesn't, and takes
  one in every call that may allocate, as in Zig. Comparing the two is a
  good way to see why: here, `drop` can't fail and needs nothing, but a
  `List` inside a struct carries an extra 16 bytes for an allocator its
  owner already has.

Try: add a `List(T).contains` method that uses `==` and call it on a
`List(*str)`. It doesn't compile: `==` won't compare slices, because it
can't know whether you mean their addresses or their contents. Switch to
`a.eq(b)`, which compares slices by contents. Then add `require(T.supports(.eq))` and call it on a list
of a struct type.

## [`calc.nox`](../../examples/calc.nox): unions, switch and errors

A lexer, a recursive-descent parser and an evaluator in 150 lines:

- `Token` is a union with payloads (`number: i64`, `op: u8`) and a bare
  variant (`end:`). Returning `.end` or `.{ .number = n }` builds one
  without naming the type, since the return type is known;
- `switch c { '+', '-', ... do { ... } else { ... } }` switches on a
  byte; on a `Token`, `switch` would have to cover every variant;
- every step that can fail returns `Result(CalcError, T)`, a union of
  the ways a calculation can fail (`unexpected_character: u8`,
  `division_by_zero:`, ...), and `try` passes errors up. `main` prints
  `e.describe()`, a method of `CalcError` that says each one in words.
  Division by zero is reported as an error, not left to the runtime
  check.

Try: add `%` to the lexer and the parser; then make the numbers `f64`
and see how much of the parser is about the numbers (almost nothing).

## [`wordfreq.nox`](../../examples/wordfreq.nox): the standard library at work

Counts words in a file (`nox run examples/wordfreq.nox -- notes.txt`)
or in a built-in sample:

- one `DebugAllocator` for the whole program, and
  `defer assert(gpa mut&.drop() == 0)` makes "nothing leaked" part of
  the program's own checks;
- `std.fs.read_file(s, a, path)` (`s`, a `Stream`: how to wait) and `text.tokenize(...)` read and split the
  text; `HashMap(*str, u32)` hashes strings by contents, because hashing
  goes through the key's type;
- `get_or_put` does one lookup for "find or insert", the usual counting
  idiom;
- `std.sort.sort_by` takes a procedure literal. The comparison only needs
  its two arguments, but it could also use locals of `main` (a closure
  passed down is fine; one can't be stored);
- output goes through a buffered `std.io.stdout.writer(s, buffer mut&)`, with
  an explicit `flush`. Forgetting the flush is a classic; try it.

Try: print the words with more than one byte that aren't ASCII (the
sample has none; add some). `std.unicode.code_points` walks a `*str` by
code point.
