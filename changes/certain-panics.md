- **What can only panic is an error at compile time.** An operation that
  would fail each time the program gets there no longer compiles, in any
  build mode: `x?` where `x` is null, a variant the union doesn't hold, an
  index or a range out of bounds (`s[s.len]`, `for i: in 0..=s.len {
  s[i]*; }`), a division by zero, an overflow, a shift by too much, a
  conversion that doesn't fit, an assertion that can't hold. The compiler
  follows values through a procedure, and into the first statements of the
  ones it calls: `divide(10, 0)` says `'divide' always panics here: division
  by zero`, and where. Before, only operations on constants were checked.
  `std.panic(...)`, `std.unreachable()` and `std.assert(false)` still
  compile, and so does code with the run-time checks turned off. **To
  update:** fix the code; a test that wants the panic puts the value in a
  `static` (`static zero: i32 = 0;`).
