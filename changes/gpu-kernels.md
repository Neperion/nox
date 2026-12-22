- **GPU kernels in Nox.** A procedure declared `proc.kernel(64)(data: *mut
  []f32, id: builtin.gpu.Ids) { ... }` runs on the GPU, 64 invocations to a
  workgroup. The compiler writes it, with the procedures it calls, as WGSL
  (`builtin.gpu.kernel(k).wgsl`), which WebGPU takes in a page and, through
  wgpu-native, on Vulkan, Metal and Direct3D 12. Its parameters are its
  buffers, with the CPU's struct layouts; `static.group` globals are
  workgroup memory, and `builtin.gpu.barrier()` and `builtin.atomic_*` work
  between invocations. Debug and safe builds keep the checks: an index out
  of bounds or an overflow stops that invocation and tells the program
  which check failed, where. What a GPU can't run is a compile error where
  it is written. Not there yet: unions with payloads, `try` and `defer` in
  kernels, textures, vertex and fragment shaders.
- **Loops over a procedure's parameters.** `for P: in f.type.params { }`
  is compiled once for each parameter's type, like a loop over `T.fields`;
  it was "not supported yet".
- **`static` variables in procedures take struct values** (`static cache:
  Cache = .{ };`), as those at the top level do, and any other value known
  while compiling. Only numbers and the like worked before.
- **`std.math.vec`'s `Mat4.perspective`, `Quat.from_axis_angle` and
  `Quat.slerp` work in the matrix's own type**, not in `f64`, so kernels can
  call them too. An `f32` slerp may differ in its last digit.
