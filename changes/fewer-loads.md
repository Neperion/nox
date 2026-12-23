- **Optimized loops read less from memory, and procedures aren't called
  twice for the same.** What each turn of a loop read again from the same
  place, or what the turn before had just written (`this.at += 1`,
  `to[i] = to[i - 1] + x[i]`), stays in a register: running sums take 7
  times less time than before, as little as with gcc. A procedure that
  only gives a value, without reading or writing anything that can
  change, is called once for the same arguments where a second call would
  give the same; for `fib(n - 1) + fib(n - 2)` that is most of the calls,
  so `fib(27)` takes 40 thousand instructions instead of 5.5 million.
  Nox's own optimizer does both, with `-O safe` and `-O fast`.
