- **Two things of the same name can change places in a file.** With two
  namespaces, types or procedures in one file that declare a procedure,
  constant or `static` of the same name, a rebuild after they changed places
  took each for the other in code that wasn't edited: the program gave wrong
  results, in debug and optimized builds. Which is which now counts for what
  is kept.
- **`builtin.stack_need` is as small after an edit as in a build from
  nothing.** When a procedure needed less stack than before, what was
  computed from the older, larger answer was kept.
- **What only a procedure's body imports is checked again after an edit.** A
  mistake in a file that is imported inside a procedure was told once, and
  the next `nox check` said the program was fine; so did it when a file
  imported by a statement of its own (`import("x.nox");`) had lost its
  `export { ... }`.
- **A warning isn't lost after an edit.** When two uses of a generic
  procedure gave the same warning and the first use went away, `nox check`
  no longer said it.
- **Mistakes are told in the file they are in.** Those in a constant or
  namespace of another file could be shown in the file that uses it, at a
  line that has nothing to do with them, once for each use.
- **Fixed: panics of the compiler** when a name that was a type stands for a
  procedure or a value after an edit, **a check that never ended** and false
  "already declared" errors when a file that can't be loaded is imported
  twice.
- **Too few or too many arguments for an `extern` or C procedure** is an error
  that says how many it takes, instead of "not supported yet".
- **A wrong `using` outside of procedures is always an error.** `using x.y;`
  with an `x` that doesn't exist was only told when some name was looked for
  in it; `nox check` could say "ok". `using i32.wrapping;` there, which does
  nothing, is an error that says so.
