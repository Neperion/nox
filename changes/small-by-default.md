- **`-O small` builds are Nox's own optimizer's**, as the other modes are,
  for x86-64 Linux and Windows, AArch64 Linux and macOS, and need no C
  compiler for a program that uses no C. A Wayland compositor of 49,000
  lines is built in 1.3 s instead of 37, and after a line is changed in
  0.1 s; the compiler in 3.6 s instead of 44, and in 0.15 s. On x86-64,
  programs are between a third smaller and 5% larger than through gcc's
  `-Os`: hello world is 11 KB (17), the compiler 5.2 MB (6.0). On AArch64
  Linux they are up to 4% larger, but hello world is 13 KB (68) and the
  compiler 4.8 MB (5.6). `--backend c` builds through the C compiler as
  before, and so does a build with `--cpu` or a `--cflag` for its
  optimizer.
- **More of a program's values are kept in registers** in optimized builds:
  one that would save more there than those already in a register takes
  their place.
