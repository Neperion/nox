- **Correct generic code compiles again.** An operation that can only panic
  is an error, also in code that may not run. In generic code that refused
  correct programs: `while to > 0 { out[to] = out[to - 1]; ... }` never runs
  for a list of one item, but was an error there, and so was a library's
  `f(x)` behind a test, for a procedure `f` that reads `x[0]`. Now it is one
  only if every instance would fail, or if the instance gets there for sure.
