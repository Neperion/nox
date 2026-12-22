- **Small structs and `Vec`s of floats are worked out all at once.** In
  programs optimized by Nox itself, `p.at += p.speed * dt` for four
  numbers side by side is one vector instruction for each step instead of
  four, and so is what is written out number by number (`x`, `y`, `z`,
  `w`) if they are made alike, on x86-64 and AArch64. A `Vec(4, f32)`
  stays in one register, also where single numbers of it are read or
  written, and a struct of two `f32`s is passed on as it came. Of 27 small
  programs that do such things, up to 16 times slower than through gcc at
  `-O3` before, 18 are as fast or faster now, and 6 take 10 to 26% longer.
- **Float constants cost less.** They are loaded from beside the code
  instead of going through an integer register on x86-64, and arithmetic
  on constants, `x * 1`, `x - 0` and divisions by powers of two are
  worked out or made cheaper when compiling.
