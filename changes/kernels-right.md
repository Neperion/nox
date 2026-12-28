- **Kernels give the CPU's results where a call has side effects** (#284,
  #285). In WGSL, the parts of a statement were not always worked out in
  Nox's order: a struct's fields written in another order than declared,
  `x == f()` with an optional, a range's start and end, `s.n += f(s.n
  mut&)`, a member given by pointer before another argument that changes it,
  `a if f() else b`, `assert(f())` in `-O fast`, `[f()].repeat(3)`, and an
  item of a vector or of an array in a struct written with what a call
  gives. A procedure given two pointers to one variable, one of them to write
  through, is now an error in a kernel: WGSL has no such pointers, and the
  procedure read an old value.
- **Kernels no longer become WGSL that the GPU library refuses** (#286):
  two optionals or tuples whose items are the same type in WGSL, an item
  captured after `and`, fields `loop` and `loop_`, a struct with an atomic
  in it written whole, a local with the name of a procedure called later, a
  name WGSL keeps (`new`), a procedure `mix` that calls WGSL's `mix`, and
  `a[9] =>` past the end of an array.
- **AMD's driver runs procedures with an early `return` right** (#288). It
  got a WGSL function wrong that has one and is called twice, such as every
  procedure that returns `null` early. The compiler now writes one `return`
  at the end of each function, unless a loop is left with one.
