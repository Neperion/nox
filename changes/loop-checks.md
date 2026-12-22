- **`-O safe` checks most loops once instead of every turn.** The bounds
  checks of `x[i - 1]`, `x[i + k]` or `m[row * width + k]`, and the
  overflow check of a sum of small numbers, are done for the first turn
  and the last before the loop starts. If neither can fail, the loop runs
  without them, and on vectors where `-O fast` would; if one can, the
  loop as it was finds it, with the same panic at the same turn as
  before. Of 14 such loops, 10 now take about as long as with `-O fast`
  (a picture blurred 6 times faster than before, characters counted by
  kind 10 times), and 12 take less than through gcc with `-O safe`.
  Nox's own optimizer does this: by default on x86-64 Linux and Windows,
  elsewhere with `--backend native`.
