- **More mistakes are told instead of "not supported yet"**: `for c: in Color`
  of a type, a module or a procedure, with a note on `Color.variants` and
  `Point.fields`, and `n = u8;` or `n = "a"&;` of a number whose type its
  uses decide.
- **Fixed: a top-level constant hid the real error.** When its value calls a
  procedure with something in it that the compiler doesn't support yet,
  that place is told now, not that the value "must be known while
  compiling".
