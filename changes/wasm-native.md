- **Web pages no longer need Clang.** `nox build --target
  wasm32-freestanding` writes the WebAssembly module itself: debug
  builds with the debug information browsers' debuggers read, and `-O
  safe`, `-O fast` and `-O small` through Nox's own optimizer. A page
  made with the `ui` library is built in 0.2 s in any mode, not in 1.1 s
  (debug), 1.9 s or, with `-O small`, 4.9 s; after a line is changed in
  0.05 s, not in 0.3 s or, with `-O small`, 4.5 s. The modules are a
  little smaller than Clang's and run about as fast. `--backend c` still
  builds through Clang, and so does a program with assembly or a
  `--cflag` for Clang's optimizer, such as `-msimd128`: Nox's own code
  has no vectors yet.
- **128-bit numbers in pages.** A program for `wasm32-freestanding` that
  divides or multiplies 128-bit integers, or uses `f80` or `f128`, links
  with Ubuntu's Clang, too: its helper procedures wanted
  `__stack_chk_fail` from a C library.
