- **First builds are faster, on Windows above all.** The parts of the
  compiler that work side by side hand each other what they made in memory
  instead of in hundreds of small files, an optimized build takes it as it
  comes, and the texts of a program's files are kept in one file. On
  GitHub's Windows machine, a debug build of the compiler itself from an
  empty cache takes 2.8 s instead of 3.8, `-O safe` 7.7 instead of 8.8, and
  `nox check` 1.2 instead of 1.4; on Linux, a debug build 1.7 s instead of
  1.8.
- **A large debug build with a procedure left to C** is the same program
  every time again, byte for byte.
