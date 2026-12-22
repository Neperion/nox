- **`-O safe` builds for x86-64 Windows are Nox's own optimizer's.** A
  program of 3,000 lines is built in 0.34 s instead of 2.3 s, and runs about
  as fast or faster (calls of a procedure to itself are slower).
  `--backend c` builds through the C compiler as before, and so does a
  build with `--cpu` or a `--cflag` for its optimizer; `-O fast` and
  `-O small` still do.
