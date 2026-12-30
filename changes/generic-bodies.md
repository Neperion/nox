- **Editing the body of a generic procedure no longer checks and compiles
  its callers again.** Only its instances are, as an edit of any other
  body has only that one checked. The compiler after an edit of
  `List.append`, which nearly all of its files use: a check 0.16 s (was
  0.56), a debug build 0.6 s (was 1.7), with `-O safe` 0.6 s and the first
  time 1.4 s (was 1.6). After a mistake in a file of the library is mended,
  the next build takes what was there before it, where it made the whole
  program again.
- **A warning missed when several files were edited at once.** If a
  procedure in one of them blocks the thread now, and a procedure with a
  `Stream` in a file that wasn't edited calls it, `nox check` and `nox
  build` with a cache said nothing until the next check of everything.
