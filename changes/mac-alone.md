- **A program with a computed import is always built.** `nox build` and `nox
  check` ended with a panic ("index out of bounds") when a small program had
  an import such as `import("a.nox" if x else "b.nox")` and imported a file
  of the library by its path (`import("std/json.nox")`).
