- **Imports that change places are seen by a rebuild.** With
  `a := import("x.nox");` and `b := import("y.nox");` swapped, renamed or
  taken out, code that uses the same names of the same modules as before was
  kept as it was: `a.two() - b.two()` could still give the old result, and
  `nox check` say nothing of a name that was gone. The names of a file's
  imports now count for what uses them.
