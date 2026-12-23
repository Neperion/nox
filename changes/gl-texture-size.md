- **Kernels that read a texture work on OpenGL**, where wgpu falls back to
  it: `photo.load(at)` and `photo.size()` gave a shader that the driver
  refused ("no matching function for call to `textureSize(sampler2D, uint)`").
