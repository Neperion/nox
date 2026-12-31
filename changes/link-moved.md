- **Debug builds after an edit link only what the edit changed.** On Linux
  (x86-64) a build writes what is new or has moved into the last debug
  program instead of linking all of it again, if that has 1 MB or more. For
  the compiler itself linking takes 1 instead of 14 ms, and a debug build
  after a small edit 41 instead of 54 ms. Such programs are 2 % larger:
  there is room for what grows.
