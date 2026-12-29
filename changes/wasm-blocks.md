- **Web pages are 2 to 5% smaller again.** WebAssembly made by Nox itself
  now has `if` and `else` where it had blocks and jumps out of them, and
  procedures with the same code, as those of a generic for several types
  of pointers, are kept once in a program without debug information. The
  Nox compiler built for WASI is 5.03 MB instead of 5.33 MB with
  `-O small`, and 7.71 MB instead of 8.08 MB with `-O fast`.
