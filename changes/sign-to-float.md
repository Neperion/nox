- **A `u16` made from an `i8` becomes the right float in a loop.** With
  `--backend native` and `-O fast` or `-O safe`, a loop that did
  `f32.from(u16.bitcast(i16.from(x)))` on several items at once gave -1
  instead of 65535 for an `x` of -1.
