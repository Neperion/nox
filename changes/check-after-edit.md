- **`nox check` after an edit takes a third less time.** The files of a
  program that an edit left as they were are parsed only when something asks
  for them. For the compiler (184 files, 216,000 lines) a check after a
  small edit takes TODO ms instead of TODO, on Linux.
- **A method attached to `Box(file)` no longer crashes the compiler** when
  another `Box` is asked for a method of that name.
