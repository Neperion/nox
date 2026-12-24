- **A field added to a type has only what depends on it compiled again.**
  A field added, removed or moved had every procedure compiled again that
  names the type. Now it is those whose code depends on it: that use a
  field that moved, copy or create a value of the type, or ask for its
  size. In a Wayland compositor of 49,000 lines, a debug build after a
  field is added to the type that all of it passes around takes 0.25
  seconds instead of 0.65.
- **No C compiler for a constant with a `()` field.** A program with one
  had a C file compiled for it, 0.08 seconds in each build.
- **`nox check` checks the defaults of a struct's fields.** A wrong one
  was only found by a build, once a literal left the field out, and was
  then said to be in the file with the literal.
