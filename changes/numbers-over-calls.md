- **Whole numbers beside many floats are right in optimized builds.** A whole
  number of 8 bytes whose bits are read as a float (a part of a tuple or an
  optional of floats, say) may be kept in a vector register. On x86-64 a
  procedure that kept one over a call could then read it in place of the
  call's result, and take the wrong way of an `if`. On AArch64 such a number
  was never put into its register, so the program went on with what was there
  before.
