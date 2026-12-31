- **A loop over items of no size works everywhere.** (#467) `for x: in list&`
  over a `[4]()` or an array of structs with no fields wrote over another
  variable in native builds: on AArch64 the loop never ended. Through C, such
  loops and arrays of `()` were errors of the C compiler.
- **`p == q` takes a `*mut T` and a `*T` in either order.** (#467) It was an
  error with the `*mut T` first, though `q == p` wasn't.
