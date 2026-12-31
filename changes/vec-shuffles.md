- **Numbers of `Vec`s are moved many at a time** by Nox's own code
  generator, however the code says it: `v.shuffle([2, 1, 0, 3])`,
  `Vec.from([a[0], b[0], a[1], b[1]])`, or a block turned around by
  `out[i][j] = rows[j][i]` in two loops. They were moved one by one. A block
  of 8 by 8 `i16`s takes 5 ns where it took 19, and red and blue trade
  places in a picture six times as fast, eleven times with AVX2.
