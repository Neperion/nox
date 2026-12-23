- **Programs that call the C library no longer wait for the C
  compiler.** On Linux and Windows, `nox build`, `nox run` and
  `nox test` make the whole program themselves, its start and its crash
  handler too; the C compiler only compiles what is C in it (C files, a
  header's inline functions). The first build of a small program takes
  about half as long: 94 ms instead of 176 ms.
