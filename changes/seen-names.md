- **Adding a line or a helper rechecks one file, not the program.** After
  an edit, a file that others import made all of them checked and
  compiled again when the edit moved a struct with defaults (one line
  more above it) or added a procedure that only that file uses. Now what
  counts for the others is what the file exports and what that names, and
  not where it is. After such an edit, a debug build of the compiler takes
  0.3 s instead of 2.1 s, and an optimized one 1.0 s instead of 2.0 s.
- **A panic in a default names the place that left it out.** When the
  default of an argument or a field failed a check (`b: i32 = 10 / n`),
  the message named the file of the call or literal, with a line of the
  file that declares the default. It is now the call or literal.
