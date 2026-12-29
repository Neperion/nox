- **Uniform buffers in kernels and shaders**: `camera: *gpu.Uniform(Camera)`
  (#297) is bound as WGSL's `var<uniform>` and read as `camera*.eye`. It
  isn't one of the 8 storage buffers every device has, and some GPUs read it
  faster. A type that WGSL lays out differently there is an error that names
  the field. (`builtin.gpu.Use` has a new variant, `uniform`.)
- **`gpu.group_load(n&)`** reads workgroup memory for the whole workgroup
  (#298), WGSL's `workgroupUniformLoad`: with that, a browser takes a barrier
  in a loop up to `n`.
- **`static.thread depth: u32 = 0;` in a kernel** (#299) is a variable of
  each invocation, WGSL's `var<private>`. It was an error.
- **`static.group rows: [2000]u32 = undefined;`** (#300) isn't cleared when a
  workgroup starts.
- `gpu.wgsl(name, R, args)` takes pointers to variables, which WGSL's
  function gets as `&x`.
