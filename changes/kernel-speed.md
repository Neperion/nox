- **Faster kernels** (#300). A write to an item of an array in a struct
  (`b.rows[i] = x`) no longer copies the array there and back, and an array,
  or a struct with one, given to a procedure as a `*T` is passed as a
  pointer, not copied. Only Direct3D's older compiler needs the copies:
  `builtin.gpu.Kernel` and `Shader` have a text of its own for it, `fxc`,
  which the gpu library takes on Direct3D 12. And `v[i] = x` writes only the
  first items of a vector when `i` is known to be one of those (`v[i % 2]`).
