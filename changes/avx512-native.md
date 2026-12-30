- **Procedures for AVX-512 use its registers of 64 bytes** in Nox's own
  code too, for `Vec` and for loops over slices, where they had those of 32.
  On one machine a sum of `u8`s takes 92 items per nanosecond, 65 with AVX2
  and 34 for every processor; one of products of `i16`s 53, 35 and 28.
- **More loops are fast in procedures for AVX2 and AVX-512**: numbers made
  larger or smaller, a choice between two, products of `i32`s, `min` and
  `max` of every integer, and shifts of each number by its own amount. On
  one machine `min` of `u32`s takes 20 items per nanosecond with AVX2 and 27
  with AVX-512, against 6.5 for every processor; such shifts 11 and 16
  against 2.
