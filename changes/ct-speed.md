- **Code that runs while compiling is more than ten times as fast.** A loop of
  half a million turns took 1.7 s and 500 MB, and takes 0.1 s and 28 MB; a
  table of 4,096 sines went from 0.9 s to 0.07 s. The value of a constant is
  worked out once: it was three times in every build, and again at each read
  by other code that runs while compiling (`TABLE[i]` made the whole table).
- **Compile-time code may take ten million steps** (one million before), and
  its arrays may have four million items (65,536 before). What takes longer
  is an error, `compile-time code runs too long`, after about a second.
- A float that comes out as `-0.0` can be worked out while compiling.
- The note about where a constant's value stopped being known names the right
  file when that is another constant's value.
