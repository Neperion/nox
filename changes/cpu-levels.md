- **A procedure can be compiled for AVX2 or AVX-512 in a program that runs
  everywhere.** It takes a proof from `std.cpu`, `sum := proc(on:
  cpu.On(.avx2), x: *[]f32) -> f32`, and is compiled for that level with what
  it calls. `cpu.best()` asks the processor and gives the proof; nothing else
  can make one, so the procedure never runs where it can't.
  `cpu.On(L).lanes(f32)` is how many items a register has. Builds for Linux
  on x86-64 with `--backend c` make the levels; in others `best()` gives
  `.common`.
