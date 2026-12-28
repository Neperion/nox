- **Floats are much faster on a chip without an FPU.** On a Cortex-M0 to
  M33, `f32` and `f64` arithmetic, comparisons and conversions are
  assembly now: arithmetic is 5 to 20 times faster, comparisons 3 times.
  On a Cortex-M3 an `f64` addition takes about 60 instructions (550
  before), a multiplication 55 (490) and a division 100 (2050), and a
  program that uses floats takes 1.2 to 2 KB less flash (`-O small`).
  With `--backend c` too, unless GCC's library for the chip is installed,
  which has its own. `nox stack` and `builtin.stack_need` count what this
  assembly takes.
