- **`std.math.Complex(T)`: complex numbers.** They hold two `f32` or `f64`
  side by side (`re`, `im`), with `polar`, `add`, `sub`, `mul`, `div`,
  `scale`, `conjugate`, `abs`, `abs_squared`, `angle`, `exp`, `sqrt` and
  `fmt`. Every library and program shares this one type. Division, roots
  and powers of `e` are right for the largest and smallest floats too,
  where the textbook formulas give 0, infinity or NaN.
