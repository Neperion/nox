- **GPU kernels read, sample and write textures.** A kernel takes one
  behind a pointer, `photo: *gpu.Texture2d(f32)` to read or `out: *mut
  gpu.StorageTexture2d(.rgba8unorm)` to write, and samplers as
  `*gpu.Sampler`. `photo.load(at)` is a `?Vec(4, f32)`, null outside the
  texture (`photo.load(at)? orelse break`), `photo.sample(sampler, at,
  level)` blends, `out.store(at, color)` writes, and a pixel stored outside
  is a failed check. `builtin.gpu` has all of WGSL's texture types but
  external ones (a video's frames), with `builtin.gpu.texture_barrier()`.
- **Generic procedures infer from a vector's length and items**: `with N:
  int, T: type { last := proc(v: Vec(N, T)) -> T { ... } }`. A generic
  procedure with a vector parameter, even a `Vec(2, f32)`, was refused with
  "argument of type 'Vec(2, f32)' does not match parameter".
- **`T.has.decl("name")` answers for any declaration.** Where that is a
  struct value (`Named.info := Info{ .n = 3 };`), it was "not supported
  yet"; where a `with` block's `require` leaves it out, that was an error.
