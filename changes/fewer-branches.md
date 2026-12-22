- **Choices between two values cost no jump.** In programs optimized by Nox
  itself, `if x > most { most = x }`, `n += 1` under a condition, and
  `a if yes else b` are worked out without a branch where little is done on
  either way, so data the processor can't guess no longer slows them down:
  a CRC runs 4 times faster, a clamp 2.5, and counting the characters
  between `'0'` and `'9'` 50, as it is done on vectors now. A range asked
  for with two comparisons is one.
