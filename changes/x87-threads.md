- **`f80` has all its digits in every thread on Windows.** Windows starts a
  thread with the CPU's wide floats rounded to the 53 bits of an `f64`, so
  `f80` was less exact in other threads than in the first.
