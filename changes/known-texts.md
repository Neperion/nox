- **A constant's f-string may use constants' fields, items and floats**
  (#290). `TITLE := f"at {SKY.at}";` at the top level failed to link for
  Windows and ARM ("no definition of nox_fs..."), and called the C compiler
  on Linux. It is now a string, as with a plain number in it, so `TITLE&` is
  a `*str`: what a top-level constant holds is worked out while compiling,
  calls included. Floats known at compile time are written then too, as
  the program would write them: `f"const RADIUS = {RADIUS};"` was an error
  at the top level.
