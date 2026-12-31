- **Products of whole numbers on vectors, also checked ones.** In debug and
  safe builds `*` of two `Vec`s of numbers of 8, 16 or 32 bits checks all of
  them at once, where it went number by number: 5 to 10 times as fast for 8
  and 16 bits, and 2 to 3 times for 32 (`i32`s from AVX2 on). Loops that
  multiply bytes go on vectors (4 times as fast), and from AVX2 on those of
  64-bit numbers.
