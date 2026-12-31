- **Choosing between two `Vec`s by a comparison.** `(a < b).select(a, b)` has
  the item of `a` where the comparison holds and that of `b` where it
  doesn't; one of the two may be a single number (`(v < 0).select(0, v)`).
  `mask.count()` is how many items are true and `mask.first()` which is the
  first (null if none is), so a search looks at 16, 32 or 64 bytes at once:
  `if (v == wanted).first()? => i: { ... }`. Each takes a few instructions on
  every processor (the smaller of two numbers one), fewer still for a
  procedure compiled for AVX2 or AVX-512. All three work in GPU kernels.
