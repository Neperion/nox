- **A false `require` is never passed over.** One whose condition the
  compiler couldn't tell in a guard compiled without a word:
  `require(same(a.type, b.type))` with literals as arguments, or a condition
  that reads a `static`. The first is worked out now, the second is an error.
- **A procedure can give the compiler any plain value.** `-> compl U` took
  numbers, bools and types; it takes texts (`compl str`), floats, unions,
  optionals, structs, tuples and arrays too, "not supported yet" before.
  Arrays and structs are data of the program: `table(T)[i]` copies one item.
- **Constants of a `with` block may have a type or be arrays**:
  `Box(T).SIZES: [2]usize = [T.size, 1];` was "not supported yet" where it
  was used.
- **`f.set(t mut&, v)` works with the fields of a tuple**, and
  `d.get(x&)(...)`, for a method `d` found in `T.decls`, works as
  lib/builtin.nox says.
- Where `try` can't choose between two variants, the error says that one of
  your own for that type is taken first.
- Clearer errors for `x := compl f()`, for a namespace as the result of a
  type function, and for `{x % 60:02}` in an f-string (how a value is shown
  comes after a `#`).
