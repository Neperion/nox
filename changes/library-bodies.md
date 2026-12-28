- **Small programs build faster from nothing.** The first build on a
  machine, or one without a cache, read all of the standard library's
  code. It now leaves out the bodies of procedures that the program
  doesn't use, and without a cache (as in the playground of the website)
  also the files that it doesn't. Hello world takes 49 ms instead of 64 ms
  on a new machine. Without a cache it takes 30 ms instead of 50 ms, and
  half the memory.
