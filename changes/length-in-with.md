- **A `with` block's procedure may use its own compile-time parameters in
  the types of the others.** `mixed := proc(n: compl usize, x: *[n + 2]f32,
  y: *[M]f32)` in `with M: usize` matched no call, and `x: *T` after
  `T: type` was an "undeclared identifier". A length made from a constant
  (`*[SIZE + 1]f32`) matched nothing there either.
