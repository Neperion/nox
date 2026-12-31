- **Procedures for AVX2 on Macs with Intel processors.** Programs built for
  `x86_64-macos` have the levels of `std.cpu` too, through Clang. `cpu.best()`
  gives `.avx2` at most there: macOS doesn't tell a program about AVX-512
  before the program has used it.
