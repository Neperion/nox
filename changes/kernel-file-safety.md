- **Kernels keep to `builtin.set_runtime_safety(false)` of a file they call.**
  Written at the top level of an imported file, it had no effect on the
  file's procedures in a kernel or shader: their checks were compiled in.
