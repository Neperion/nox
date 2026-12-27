- **Every read and write through a volatile pointer happens in optimized
  builds.** With `-O safe`, `-O fast` or `-O small`, programs, kernels and
  firmware whose machine code Nox makes itself read `p*` once where it stood
  twice (so `while status* == 0 { }` never ended), and wrote only the last of
  several values stored in a row. Debug builds and those through a C compiler
  were right.
