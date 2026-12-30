- **A program can ask what the processor has, and use it.**
  `std.cpu.has(.avx2)` says whether the processor that runs the program has
  a feature and the system lets programs use it, so that one program is as
  fast as a new processor allows and still runs on an old one. It knows
  x86-64's features from SSE3 to AVX-512, and those of 64-bit Arm on Linux
  and macOS.
- **A procedure can return what inline assembly makes.** With `-O safe` or
  `-O fast` the compiler stopped with "inline assembly with its result
  elsewhere" when the result was too large for registers.
