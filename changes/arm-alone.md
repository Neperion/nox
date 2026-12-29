- **Programs for ARM Linux are built without a C compiler.** A program that
  uses no C for `aarch64-linux` needs no C compiler and no C library for it,
  on whatever system it is built, as for x86-64 Linux: Nox assembles and
  links it itself, into one static program that runs on any distribution.
  Hello world has 170 KB instead of 233 (`-O fast`: 135 instead of 202),
  and on an ARM machine its first build takes 30 ms instead of 44.
- **The compiler for ARM Linux is one static program.** It runs on any
  64-bit ARM Linux, whichever C library that has.
- **A C header that can't be read is asked for once.** The C compiler was
  asked for it again wherever the program used it: `nox check` of a large
  program that uses headers which aren't installed took 20 s, now 3.
