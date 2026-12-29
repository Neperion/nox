- **Libraries are made in machine code, five to eight times faster.**
  `nox build --lib` and `--shared` went through C. Now Nox makes them itself for
  Linux, Windows and macOS on Apple silicon, as it does programs: after an edit
  12 ms instead of 80 on Linux, 18 instead of 148 on a Mac. A static library
  needs no C compiler, nor do a `.dll` and a `.dylib`; a `.so` needs it once,
  to find the C library it is loaded with.
- **Two Nox libraries in one C program.** Linking a second static library
  failed with "multiple definition" of everything that both had of the standard
  library. A library now gives others the names of its `extern` procedures only.
- **Any number of Nox libraries loaded while a program runs.** On x86-64 Linux
  `dlopen` stopped at the fourth debug one, or at one with more than 2 KB of
  thread-local variables: "cannot allocate memory in static TLS block".
- **`nox build --shared` with C files.** A C file with a `static` thread-local
  variable didn't link (it wasn't compiled with `-fPIC`), and a `.dll` with one
  needed `libgcc_s_seh-1.dll` beside it. A `.dll` that MinGW's linker made could
  crash at the first use of a thread-local variable of Nox's: GNU ld 2.42
  lists it among the addresses that Windows corrects.
- **Windows programs with `extern "kernel32"` built where there is Clang, but no
  MinGW.** They stopped with "has no C library for x86_64-windows", though they
  built where there was no C compiler at all.
