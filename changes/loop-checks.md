- **`-O safe` checks many loops once instead of every turn.** The bounds
  checks of `x[i - 1]`, `x[i + k]` or `m[row * width + k]`, and the
  overflow check of a sum of small numbers, are done for the first turn
  and the last before the loop starts. If neither can fail, the loop runs
  without them, and on vectors where `-O fast` would; if one can, the
  loop as it was finds it, with the same panic at the same turn as
  before. Of 14 loops with such checks, 9 take less time than before: a
  picture blurred 6 times less, characters counted by kind 10 times, and
  7 of them now as little as with `-O fast`. Nox's own optimizer does
  this: by default on x86-64 Linux and Windows, elsewhere with `--backend
  native`.
