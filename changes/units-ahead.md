- **Builds after an edit take less time again.** What the last build of a
  program needed besides its files, the machine code of what didn't
  change and the C headers, is read on the other cores while the program
  is checked. The compiler builds in 0.21 s after an edit instead of
  0.24 s.
