- **A program with a C header that refuses its system with an error is
  rebuilt like any other.** Such a header (WASI's `sys/mman.h` and
  `signal.h` say `#error`), imported for other systems only, was read again
  in every build, and since it was the one thing the build couldn't
  compare, everything was made again. The compiler as a `wasm32-wasi`
  program is built in 0.19 s after a line is changed instead of 2.3 s.
- **Optimized WebAssembly keeps procedures with a call through a pointer.**
  They, and with them the files they are in, were optimized again after
  every edit. With the change above, the compiler with `-O small` is built
  in 0.15 s after an edit instead of 2.3 s.
