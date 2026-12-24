- **Debug builds of web pages no longer need Clang.** `nox build
  --target wasm32-freestanding` writes the WebAssembly module itself in
  debug mode, with the debug information browsers' debuggers read. A
  page made with the `ui` library is built in 0.2 s instead of 1.1, and
  in 0.04 s after a line is changed instead of 0.3. The other modes, and
  programs with assembly, still go through Clang (`--backend c` always
  does).
- **128-bit numbers in pages.** A program for `wasm32-freestanding` that
  divides or multiplies 128-bit integers, or uses `f80` or `f128`, links
  with Ubuntu's Clang, too: its helper procedures wanted
  `__stack_chk_fail` from a C library.
