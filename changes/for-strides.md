- **`by` works the same on everything a `for` goes over.** A negative step
  goes backwards from the last item on arrays, slices and strings, as it
  did on ranges only: `for x: in xs by -1`. Compile-time lists (`T.fields`,
  `P.params`) and the ranges beside them take `by` too, and a range beside
  one needs its start, as in any `for` (`i: in ..n` is an error: write
  `0..n`).
- **Very long strides over an array** (near 2^31 or 2^63) visited no item,
  or read outside the array, in programs built through C, and one near 2^63
  stopped the native code generator. They visit the first item.
- **A `for` over `s*`, `a[1..n]` or `"text"` runs while compiling,** so a
  constant can be computed by one.
- **`nox fmt` keeps the space in `0.. by 2`.** It wrote `0..by 2`.
