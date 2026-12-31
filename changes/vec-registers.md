- **`Vec` operations take whole vector registers in Nox's own code**:
  comparisons, `any` and `all` of a mask, shifts, conversions to items of
  another size or between integers and floats, `min`, `max` and operators
  with one number for every item went item by item. On one machine a search
  of 4 KB with `Vec(64, u8)` takes 141 ns where it took 3,594, 8-bit pixels
  made 16-bit and back 14 items per nanosecond against 1.2, and shifts of
  `u16`s 25 against 5. The code is smaller too: whether all of four numbers
  lie between two others is 42 bytes, not 324.
- **A checked build looks at all items of a `Vec` at once** where `+`, `-`,
  a unary `-` or a conversion to a smaller type may overflow. On one machine
  sums of `i32`s take 3.0 items per nanosecond in `-O safe` for every
  processor and 10 with AVX-512, where they took 2.7 and 1.8.
- **Fixed: `Vec(4, u8).from(floats)` checks that each number fits**, as
  `u8.from` of one float does. In checked builds such a conversion gave a
  wrong number without a panic.
