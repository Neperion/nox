- **A vector keeps all of its numbers around a loop.** In an optimized
  build, a procedure with more vectors than the processor has registers
  that also read a single number of one (`v[0]`) could lose the others: a
  loop in between, over numbers only, borrowed the vector's register and
  gave back just the first 8 bytes.
