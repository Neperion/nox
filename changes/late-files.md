- **`nox check` of a large program finds the mistakes in a file that only the
  body of a procedure imports.** From 256 KB of source to check on it said
  `ok` whatever was in such a file; a build found them.
- **A program with such a file is checked and built after an edit as quickly
  as any other.** Every edit made all of it be checked again: 50 ms instead of
  10 for 12,000 lines, and 90 ms instead of 30 for a build.
- **Optimized builds of very large procedures take a third of the memory or
  less.** A `main` that calls 4,800 procedures once each, all put into it, took
  2.5 GB and takes 0.6, in 1.1 s instead of 1.6.
