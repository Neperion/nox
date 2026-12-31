- **`std.sort.sort` sorts numbers many at a time** on processors with AVX2 or
  AVX-512, 3 to 12 times faster. A million `i32`s take 5 milliseconds, not 24,
  and a million `f64`s 9, not 26; a hundred `i32`s 0.15 microseconds, not 1.4
  (on a cloud Xeon with AVX-512, about as fast as NumPy there; with AVX2
  alone the longer ones take up to twice that). Bytes are counted on every
  processor: a million in 0.35 milliseconds, not 12. An optimized program that sorts
  numbers grows by 12 KB for each processor and size of number.
- **Floats have one order in `std.sort`**: those that are no number (NaN) come
  after all others, for `before`, `stable_sort`, `is_sorted`, `binary_search`
  and `PriorityQueue` too, and `sort` puts -0 before 0. Before, one NaN could
  leave everything around it out of order. And `stable_sort` of integers no
  longer allocates.
- **`shuffle` of a whole `Vec` of 32 or 64 bytes** is one instruction with AVX2 and
  AVX-512, also where numbers go from one half to the other.
