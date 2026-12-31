- **A default never runs a procedure in the program.** (breaking) Leaving
  out a field or an argument shows no call, so its default must now be
  known while compiling: `id: u32 = next_id()` and one that reads a
  `static` are errors, told where the default is written. A call that the
  compiler can run (`std.mem.empty(T)`, a table that a procedure makes) is
  run by it, once, where it used to run in the program at each literal.
  Where a default has to run, take it out and write the call where the
  value is made.
- **`for` over something with a `next`** is still an error, and now shows
  the loop to write: `while it mut&.next()? => x: { }`. Over a `List` it
  names `list.elems`.
- **`std.math.sqrt` in a constant.** `ROOT: f64 = std.math.sqrt(2.0);` is
  worked out while compiling, as `builtin.sqrt(2.0)` was.
