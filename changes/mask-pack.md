- **`(v < p).pack(v)` keeps what a comparison holds for.** The items of a `Vec`
  that a mask chooses, moved to the front in their order, zeros after them;
  `count()` says how many they are. So a loop filters a slice many items at a
  time, without a question for each. It is an instruction with AVX-512, a few
  with AVX2 and on AArch64, a loop elsewhere, and works in GPU kernels.
