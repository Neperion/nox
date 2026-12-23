- **Very long procedures and files with very many declarations are
  compiled in time that grows with their size, not with its square.** A
  procedure of 4,000 `if`s is built with `-O safe` in 0.2 s instead of
  3.1 s, one of 32,000 calls in 1.5 s instead of 3.9 s, and one of 1,000
  loops takes 0.7 GB instead of 4.4 GB; a file with 4,000 unused
  procedures is checked in 0.1 s instead of 1.7 s, and one procedure with
  16,000 locals no longer needs 6 GB for that. The compiler itself is
  built 5% faster with `-O safe`.
- **Debug builds are 2% smaller.** The blocks that only lead on to the
  next one are where they are written, so that more temporaries share a
  place in the frame.
