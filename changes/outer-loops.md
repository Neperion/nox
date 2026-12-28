- **Loops in loops run on vectors.** Optimized builds do several turns of
  an outer loop at once where the inner one can't be, or does too little:
  a matrix product by the book (`sum += a[i][k] * b[k][j]`), a filter over
  a line (`sum += x[i + k] * h[k]`), one that keeps what it makes within
  limits. They take a half to a twentieth of the time.
- **A question with one answer is asked once.** `if add { sum += x } else
  { sum -= x }` in a loop asks before the loop now, not in every turn, and
  so does one whose answer changes once (`if i >= step`). Either loop can
  run on vectors then.
- **Real programs run faster in optimized builds.** Decoding 49 pictures
  and sounds (PNG, JPEG, WebP, MP3, Opus and others) takes about 15% less
  time with `-O fast`.
