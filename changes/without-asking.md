- **Programs for Windows are built without MinGW.** A program that uses no C
  for x86-64 Windows (`extern` procedures of Windows' DLLs and of its C
  runtime are fine) needs no C compiler, neither there nor on another
  system: Nox links it with the C runtime that is part of Windows 10 and
  later. Hello world has 66 KB instead of 96 (`-O fast`: 13 instead of
  45), and its first build ever on Windows takes 72 ms instead of 131.
- **The C compiler is looked for only when a program needs it.** The first
  build ever of a program without C takes 35 ms instead of 44 on x86-64
  Linux, and 32 instead of 53 for WASI.
- **A file with a long procedure before thousands of short ones is checked
  faster.** Each of the short ones took as long as the names in the long one
  are many: a file of 50,000 lines takes 165 ms instead of 400.
