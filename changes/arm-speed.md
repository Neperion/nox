- **Loops over images and sound are 2 to 20 times faster** in `-O safe` and
  `-O fast` programs, on x86-64 and ARM. Those that use `T.saturating`,
  `std.math.clamp` before a smaller type, the larger or smaller of two, how
  far apart two are, or products and sums of 16-bit numbers do 4 to 16 of
  them at once, and so do loops over structs of three on ARM.
- **Searches that halve what is left, and heaps, are up to 2.7 times
  faster**: they choose the next half or child without a branch.
