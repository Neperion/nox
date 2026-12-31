- **Procedures for AVX2 and AVX-512 on Windows.** `cpu.best()` and
  `cpu.on(.avx2)` give the proofs of `std.cpu` in programs for x86-64 Windows
  too, and Nox's own code generator makes the levels there as for Linux. So
  `std`'s searches and every library that takes a proof are faster there
  without a change.
