- **`nox check` of a large program finds the mistakes in a file that only the
  body of a procedure imports.** From 256 KB of source to check on it said
  `ok` whatever was in such a file; a build found them.
- **A program with such a file is checked and built after an edit as quickly
  as any other.** Every edit made all of it be checked again: 50 ms instead of
  10 for 12,000 lines, and 90 ms instead of 30 for a build.
- **Optimized builds of very large procedures take a third of the memory or
  less.** A `main` that calls 4,800 procedures once each, all put into it, took
  2.5 GB and takes 0.6, in 1.1 s instead of 1.6.
- **The language server survives names declared as each other.** `A := B;
  B := A;` or `A := A;`, as they are for a moment while someone types, ended it
  with a stack overflow at the next request.
- **The editor tells every error after an edit.** It could miss one that
  `nox check` tells, in a program with a file that attaches methods to
  another's type and that only a procedure imports.
- **Hovers on the fields of a struct declared in a procedure work after any
  edit.** After some they said `(not resolved)`.
