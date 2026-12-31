- **`std.math.floor`, `ceil`, `trunc`, `round` and `round_even` are 4 to 15
  times as fast in a loop, and those of `std.math.vec` on a `Vec`**: they no
  longer branch. In a procedure for AVX2 or AVX-512, on AArch64 and in
  WebAssembly each is one instruction. On one machine `floor` of `f32`s takes
  3.3 items per nanosecond for every processor, 21 with AVX2 and 29 with
  AVX-512, where it took 0.45 to 0.5. The results are the same bits.
- **`builtin.floor`, `ceil`, `trunc`, `round_even` and `has_rounding`** are
  those instructions, for libraries, as `builtin.fma` and `has_fma` are.
