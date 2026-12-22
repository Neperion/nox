- **`switch` takes any number the compiler already knows.** `switch n & 3`
  with an `n` that never changes, or `switch SIZE * 2` with a constant, was
  "not supported yet"; it now runs like any other `switch`.
- **An `if` under an operator keeps its own type in a conversion.**
  `i32.truncate(~(a if c else b))` with `i64` values was an error ("cannot
  convert value of type 'i64' to 'i32'"), though `i32.truncate(~a)` wasn't.
- **`==` on two slices names the method that compares their contents.** The
  error pointed to `std.mem.eql`, which doesn't exist; it says `a.eq(b)`
  now.
