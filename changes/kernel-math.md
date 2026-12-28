- **What kernels had to take from WGSL is in `std.math`** (#295), so the same
  procedure runs on the CPU too: `trunc`, `fract`, `sign`, `lerp`, `step`,
  `smoothstep`, `fma` (rounded once, as the processor's), `copysign`,
  `is_nan` and `inverse_sqrt`. In a kernel they are the GPU's own. All of
  std.math's float functions take an `f16` too.
- **`std.math.vec` works on vectors of integers**: `min`, `max`, `clamp`,
  `dot`, `abs` and `sign`. New item by item: `trunc`, `fract`, `round`,
  `round_even`, `inverse_sqrt`, `exp`, `exp2`, `log`, `log2`, `pow`, `sin`,
  `cos`, `fma`, `step`, `smoothstep`, `sign`. New for small numbers in a
  `u32`: `pack4x8unorm`, `pack2x16float` and WGSL's others, with their
  `unpack...`.
- **`T.bitcast(x)` works on vectors**: `Vec(2, u32).bitcast(v)`, between
  vectors, arrays and numbers of the same size, also at compile time.
