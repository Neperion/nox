- **The checks of a build walk your code fewer times.** The unused
  names, values and guards that a build warns about are found with one
  walk over each procedure instead of five. Building the compiler takes
  about 3% less work, and the compiler is 1 MB smaller.
- **Long chains of tests jump straight to the right one in optimized
  programs.** `if k == 0 { ... } else if k == 1 { ... }` with six tests or
  more becomes a jump table, as a `switch` does, and so does an `if` for
  each variant of a union.
- **A constant used only as a kernel's size isn't called unused.**
  `proc.kernel(SIZE)` counted as no use of `SIZE`.
