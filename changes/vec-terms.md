- **Products of `Vec`s made from numbers of 16 or 8 bits, and sums of them,
  take a third of the time** on x86-64 with Nox's own code generator:
  `(a + b) * 2217 - b * 7567` of `Vec(8, i32)`s that come from
  `Vec(8, i16)`s is made two products at a time, in one instruction. One
  pass of a JPEG block's transform takes 13 ns for every processor where it
  took 37, and 10 with AVX2.
