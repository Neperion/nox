- **The compiler's cache keeps to 5 GB.** What was used longest ago goes
  first; before, only what five days didn't use went, and every new version
  of the compiler starts afresh, so that a day of work on Nox itself could
  fill 20 GB. `NOX_CACHE_SIZE=2000` makes it 2000 MB. The clearing up runs
  beside the build.
- `["a"&, name*]&` and `[(null, 1)]&` say what is wrong instead of "not
  supported yet", and `[n, 5]&` works where nothing says yet what `n` is.
- **A program nested thousands of levels deep is an error at its line**,
  not a stack overflow of the compiler: `((((...`, a sum of thousands of
  terms, blocks in blocks. So it is in the formatter, the editor and `nox
  translate-c`.
