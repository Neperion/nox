- **First builds do less twice.** What each file declares and names is
  worked out once, on every core, instead of by each process that checks a
  part of the program, and a debug build's cache no longer keeps what only
  a rare rebuild would read. A first debug build of the compiler takes 6%
  less work and leaves a quarter less in the cache.
