- **Optimized builds of some programs no longer crash the compiler.**
  (#163) With `-O safe` or `-O fast`, a value chosen by a bit
  of a number in memory (`a if flags & 1 != 0 else b`), in a procedure
  with more values than registers, could end in "panic: index out of
  bounds: index 4294967295" at `compiler/x64.nox`.
