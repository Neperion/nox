- **Release builds of large programs use every core.** The threads that
  optimize a program waited for each other wherever procedures call each
  other in long chains. On four cores a program of 350,000 lines builds
  in 2.5 s with `-O fast` instead of 10.4 s, and in 3.3 s with `-O safe`
  instead of 12.6 s; after an edit, in 0.35 s and 0.57 s instead of 0.85
  and 1.15 s. The compiler (138,000 lines) builds in 3.9 s instead of
  5.0 s. The programs are the same, byte for byte.
