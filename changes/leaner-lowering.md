- **First builds do less twice.** What each file declares and names is
  worked out once, on every core, instead of by each process that checks a
  part of the program, and a debug build's cache keeps no longer what only
  a rare rebuild would read. A first debug build of the compiler takes
  about 9% less time and work (1.38 s instead of 1.52 s on 4 cores), and
  leaves a quarter less in the cache.
