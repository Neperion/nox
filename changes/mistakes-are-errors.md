- **A mistake no longer hangs or crashes the compiler.** Random mistakes in
  51,000 programs found thirteen that did, all errors at their line now: types
  and procedures that ask for copies of themselves without end, arrays and
  variables no memory holds, a union's tag value that doesn't fit its type,
  a file that ends inside a procedure, a name that isn't text in
  `extern "..."` or `read_file(...)`, `translate-c` on a number like `09`.
- **Arguments for `compl` parameters are checked against their type** at the
  call: `300` for a `compl u8` became 44, and one of the wrong kind was an
  error deep inside the procedure or "not supported yet". A `T: type`
  parameter may have a default.
- **A union's tag values are checked**: one that is negative, too large,
  used twice (`union.open` may still name a value twice) or left without a
  number after the largest was accepted and gave wrong tags. Constants may
  be used for them.
- **Literals can be used where they stand**: `[1, 2, 3][i]`, `(a, b).1`,
  `(1, 2) == pair`; a tuple of types is a tuple type wherever a type is
  expected (`List((i32, bool))`, `Pair := (i32, bool);`).
- **Clearer errors** for about 40 mistakes that said "not supported yet":
  calling a number, indexing a struct, comparing procedures, printing
  `null`, `try` where the return type can't hold the error, `x: T := value`,
  a statement outside of procedures that can't run while compiling.
- **Windows programs have a stack of 8 MB**, as on Linux and macOS, instead
  of the 2 MB the linker chooses; so have the threads they start. Only the
  part in use takes memory. `--cflag -Wl,--stack,N` makes it N bytes.
