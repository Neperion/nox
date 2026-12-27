- **`std.math.clz`, `ctz`, `pop_count`, `byte_swap` and `bit_reverse` no
  longer go bit by bit.** The first four are one or two of the processor's
  own instructions where it has them, and all five can now run at compile
  time.
- **Taking and giving back small blocks of `std.heap.allocator` is up to 40%
  faster**: finding the size of a block takes no loop any more.
- **A procedure that runs at compile time may use `T.bitcast(x)`** of
  numbers.
