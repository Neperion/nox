- **WGSL in kernels and shaders, the way assembly is in programs.**
  `gpu.wgsl("%[sum] = %[a] + %[b];", .{ .a = a, .b = b }, struct { sum: u32
  }).sum` puts WGSL into a procedure the GPU runs: values, buffers, textures
  and workgroup memory are its inputs. `gpu.wgsl(builtin.read_file("noise.wgsl"));`
  at the top level brings in a file of WGSL functions, which `extern
  simplex: proc(p: Vec(3, f32)) -> f32;` declares: a kernel that calls one
  gets it with what it uses. The compiler compares the types, and looks
  into the text for barriers, atomics and what it does with textures.
