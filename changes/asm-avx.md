- **Inline assembly with AVX, AVX2, FMA, F16C and AVX-512 needs no C
  compiler.** Nox's own assembler knew only SSE2, so a program with
  faster code for wider processors could be built only where gcc or clang
  was installed. It now writes these instructions itself, masks and
  rounding included, in the bytes GNU as makes. The registers that only
  AVX-512 has, `xmm16` to `xmm31`, can be among those the text changes.
