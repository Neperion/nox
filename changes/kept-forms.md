- **Optimized rebuilds read only what changed.** A build with `-O safe` or
  `-O fast` after an edit read every procedure of the program from the
  cache to find what the optimizer had made of it. It now finds that by a
  hash kept with each, and reads only those it makes again. The compiler
  after an edit: 0.7 s instead of 1.0 s.
