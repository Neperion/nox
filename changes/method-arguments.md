- **A method that doesn't fit its arguments says which one.** (#386) With
  `with T: type { Queue.write := proc(self: Self, buffer: Buffer(T), from:
  usize, items: *[]T) ... }`, items of another type after a plain number
  (`queue.write(particles, 0, numbers&)`) were "not supported yet": now
  the error names the argument and the parameter. When the arguments give
  a `T` that the block's `require` refuses, the error is what the
  `require` says, not "has no method".
