- **Loops over small numbers with signs run on vectors in full width.** The
  difference of two bytes fits 16 bits, and that is what an optimized build
  works with now: the distance between two pictures (`d := i32.from(a) -
  i32.from(b); sum += d * d`) takes a third of the time. Loops that go from
  the last item to the first run on vectors too, so an array is reversed
  2.6 times as fast.
- **Loops with many values run faster.** What a loop needs all the time gets
  a register, even if something that is only needed after it has to wait in
  memory meanwhile, and a small struct like a colour is copied as one
  number. With `-O fast`, decoding 49 pictures and sounds takes about as
  long as with GCC now, and the compiler itself runs 4% fewer instructions.
