- **`vec.pack4xu8(a) ^ x` in a kernel is right on Direct3D 12 and Metal.**
  wgpu writes the four bytes of `pack4xu8` and `pack4xu8_clamp` there as
  `a | b | c | d` without brackets, so an operator beside them took only the
  first or the last. What the compiler writes now has them.
