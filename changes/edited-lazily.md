- **An edited file is no longer read from end to end.** After an edit, a
  build and `nox check` parse and lint only the procedures the edit
  changed, and take the values of the program's tables and other globals
  from the last build. The compiler builds in 0.15 s after an edit
  instead of 0.18 s, and a program that is one file of 170 KB in 0.05 s
  instead of 0.07 s.
