- **`-O small` builds for x86-64 Linux and Windows are Nox's own
  optimizer's**, as the other modes are, and need no C compiler for a
  program that uses no C. A Wayland compositor of 49,000 lines is built in
  1.3 s instead of 37, and after a line is changed in 0.1 s; the compiler
  in 3.6 s instead of 44, and in 0.15 s. Programs are between a third smaller
  and 5% larger than through gcc's `-Os`: hello world is 11 KB (17), the
  compiler 5.2 MB (6.0). `--backend c` builds through the C compiler as
  before, and so does a build with `--cpu` or a `--cflag` for its
  optimizer.
- **More of a program's values are kept in registers** in optimized builds:
  one that would save more there than those already in a register takes
  their place.
