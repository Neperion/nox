- **Procedures for AVX2 need no C compiler.** Nox's own code generator makes
  the levels of `std.cpu` for Linux on x86-64, with registers of 32 bytes in
  optimized builds, for `Vec` and for loops over slices alike. On one
  machine, blending two pictures (`u8`) went from 11.6 to 21 items per
  nanosecond, a filter of nine steps from 1.4 to 2.1 and a sum from 20 to
  35.
- **An array of `Vec`s stays in registers.** `t: [4]V` that a loop adds up
  in was read from memory and written back each turn when the loop over its
  items was counted out: such a sum is now three times as fast, on every
  processor.
