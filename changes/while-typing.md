- **A half typed line is one error, on that line.** `total :=`, `for x: in`,
  `foo(a,` or a field without its comma was read together with the lines
  below, so the error was in one of those, and up to hundreds of others
  followed. The error is now at the end of the line that isn't finished, and
  the rest of the file is checked as if it were. Where a list goes on
  without a comma the message says so: `expected ',' or ')'`.
- **Typing the first line of a declaration again no longer unsettles the
  program.** While the first line of a procedure, type or constant doesn't
  parse, `nox check` and the editor take the declaration for what it was
  at the last check without an error, instead of reporting everything that
  uses it. The check of the compiler in such a moment takes less than 0.1 s
  instead of up to 0.7 s.
- **A statement outside of any procedure doesn't hide the other errors.**
- **The editor's first errors after a file is opened come sooner**: 0.2 s
  after the first keystroke instead of 0.5 s in a file of 12,000 lines.
- **`x := return y` has to be on one line.** A `return`, `break` or
  `continue` on the line after `=` is a statement of its own, and what is
  before it unfinished.
- **`x*` and `x&` at the end of a line are a dereference and an address.** A
  product or a bit-and that goes on in the next line has a space before its
  sign, `x *`, as `nox fmt` writes it.
