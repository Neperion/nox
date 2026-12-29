- **Programs for macOS are built without Apple's developer tools.** A program
  that uses no C for Apple silicon needs no C compiler, no headers and no
  linker, neither on a Mac nor on another system: Nox links it with the
  libraries that are part of macOS (`extern` procedures of those are fine).
  It runs on macOS 11 and later (or from the version that
  `MACOSX_DEPLOYMENT_TARGET` names) and is signed as Apple's linker signs one.
- **A program with a computed import is always built.** `nox build` and `nox
  check` ended with a panic ("index out of bounds") when a small program had
  an import such as `import("a.nox" if x else "b.nox")` and imported a file
  of the library by its path (`import("std/json.nox")`).
