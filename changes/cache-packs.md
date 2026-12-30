- **Builds from nothing are quicker on Windows.** What the cache keeps of
  one, hundreds of small files before, goes into a few large ones, and
  Windows takes milliseconds for each file. On GitHub's Windows machine,
  with the virus protection on, the compiler itself builds in 3.0 s instead
  of 4.1 (`-O fast`: 5.9 s instead of 7.5), and hello world in 124 ms
  instead of 145 (`-O fast`: 127 ms instead of 163).
