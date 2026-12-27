- **First builds are faster.** The C headers a program imports are
  preprocessed at the same time, beside the check, where a first build ran
  the C compiler for one after the other: a Wayland compositor of 50,000
  lines that imports nine takes 0.89 s instead of 1.06 s from nothing. On
  Windows the compiler shares the work between fewer processes, writes its
  cache beside the link, and doesn't compile a C file any more for a
  program that lists its environment. An optimized build from nothing takes
  2% less processor time.
- **Programs started from several threads at once on Windows** no longer
  inherit each other's pipes, which kept a `std.process.run` waiting until
  the other thread's program ended too.
- **`i128`'s smallest value in a constant** no longer stops the compiler
  where it is divided or multiplied.
