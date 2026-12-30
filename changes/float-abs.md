- **`std.math.abs` of a float is what `fabs` is.** `abs(-0.0)` was `-0.0`,
  whose `1 / x` is minus infinity: now it is `0.0`. The sign is taken off
  without a branch, which the processor guessed wrong half of the time where
  signs have no pattern: a loop over such numbers is up to four times as
  fast.
