- **Products of several factors in parentheses are read right** (#289).
  `a * b * (c) * (d)` and `1.0 * g*(b) * (c)` stopped with "cannot
  dereference a value of type 'f32'": of several `*` that may be a call
  through a pointer, only some were left to the types. `c - d*-e` was an
  "ambiguous '*'". Deeply nested ones (`x * (a + x * (b + ...))`) no longer
  take twice as long to read with each level.
- **Numbers without a type take the type around them in more places**
  (#291): `s * (1.0 if c else 2.0)` and `s + (1.0 if c else 2.0) * 3.0` are
  `f32`s when `s` is, also with a vector `s`; `x: u32 = [0, 170, 4][k]`; the
  items of a vector literal. `x := 1 if c else 2` leaves the type to what
  `x` is used for, as `x := 1` does. A literal beside a value takes its
  type: `v if c else [0.0, 1.0]`, `p if c else .{ .x = 1 }`,
  `colour if c else .red`. `b & ~0x1fff` with an unsigned `b` clears those
  bits (it was "value -8192 does not fit in 'u32'"). `Vec(2, f32){ x, y }`
  writes a vector out.
- **No warning about relaxed atomics in kernels** (#292): the one that asks
  for `.seq_cst` or a fence, which a kernel can't have.
- **`compl` parameters work in a `with T: type` block** (#293). A call of
  such a procedure was "no matching instance", with the argument's own type
  "does not match parameter".
- **`r.ok orelse null` of a `Result(E, ?T)` is a `?T`** (#294), null when
  there is no value or the result is an error. It was a `??T` that is never
  null. To tell the two apart, look at `r.ok` first (`if r.ok => x: { }`).
