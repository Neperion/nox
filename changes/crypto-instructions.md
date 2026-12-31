- **AES-GCM and SHA-256 use the processor's own instructions.** Nothing
  changes in a program: `std.crypto`, `std.hash.sha256`, `std.tls` and
  `std.http` ask the processor when they run, and use its instructions for
  AES, SHA-256 and carry-less products where it has them (x86-64, and
  64-bit Arm on Linux and macOS), without `--cpu`. On a 2.1 GHz Xeon,
  AES-256-GCM of 16 KB records goes from 0.04 to 4 GB/s and SHA-256 from
  0.23 to 1.2 GB/s. The bytes are the same as before.
- **TLS asks for AES first where the processor is fast at it.** `std.tls`
  preferred ChaCha20 everywhere. A client offers, and a server takes, AES
  first on a processor with instructions for it, and ChaCha20 on others; a
  server takes ChaCha20 for a client that asks for it first.
- **More inline assembly without the C compiler.** Nox's own assembler
  knows most of SSSE3 to SSE4.2, AES, SHA and `pclmulqdq` on x86-64, and on
  AArch64 vectors of integers (`add v0.4s, v1.4s, v2.4s`) and the
  instructions of AES, SHA and polynomials. A procedure with them went to
  the C compiler.
