- **`std.math.fma` is the processor's own instruction where there is one.**
  That is on every AArch64, and on x86-64 in a procedure that takes a proof
  of `.avx2` or `.avx512` from `std.cpu`, for numbers, `Vec`s and loops over
  slices. The bits are the same everywhere. On one machine a dot product
  with it went from 0.4 to 27 items per nanosecond.
- **`builtin.fma` and `builtin.has_fma`** are that instruction and whether
  the procedure may use it, for code that would rather do `a * b + c` where
  there is none.
