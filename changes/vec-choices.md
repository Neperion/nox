- **Loops with an `if` around a store are on vectors.**
  `if a < b { out[i] = a } else { out[i] = b }` over arrays, and
  `if x[k] > most[k] { most[k] = x[k] }` over a `Vec` or a local array, went
  number by number with a jump for each. On numbers in no order the first is
  now 8 times as fast on every processor and 18 times with AVX-512, the
  second twice and 6 times.
