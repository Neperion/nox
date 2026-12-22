- **`-O safe` builds ten times faster on x86-64 Linux.** Nox's own optimizer
  makes them by default there: the compiler builds itself in 7 s instead of
  72. It now does simple loops over arrays several items at a time (SSE2:
  fills, sums of two arrays, structs like `{ x, y, z }`, loops with bounds
  checks), and lets a small procedure that calls itself take several steps
  per call. `--backend c` builds through the C compiler as before, and so
  does a build with `--cpu` or a `--cflag` for its optimizer; `-O fast`,
  `-O small` and the other targets still do.
- **`nox size` and `nox stack` measure what `nox build` makes.** With the
  same options they now work on the same machine code, `-O debug` and
  `-O safe` included. `--cpu NAME` for x86 is the C compiler's `-march`
  (gcc refused `--cpu x86-64-v3`).
