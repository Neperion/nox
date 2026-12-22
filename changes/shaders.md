- **Vertex and fragment shaders in Nox.** `place := proc.vertex(camera:
  *Camera, quad: Quad) -> Corner { ... }` runs for each corner of a
  triangle and `shade := proc.fragment(photo: *gpu.Texture2d(f32), smooth:
  *gpu.Sampler, corner: Corner) -> Vec(4, f32) { ... }` for each pixel.
  Pointers are bindings, as in a kernel; other parameters are the vertex
  buffers and what the vertex shader returns, a struct with a field of type
  `gpu.Position`. `gpu.VertexIds`, `gpu.PixelIds`, `gpu.Depth`,
  `gpu.discard()`, `gpu.dpdx`, `dpdy` and `fwidth` are the rest, and
  `photo.sample(sampler, at)` without a level is the GPU's choice of it.
  `builtin.gpu.shader(s)` is what a library draws with (gpu's
  `device.drawing(place, shade, ...)`). Debug and safe builds keep the
  checks: a pixel or triangle that fails one isn't drawn.
