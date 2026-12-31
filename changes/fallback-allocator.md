- **`std.heap.FallbackAllocator`** (#459) takes from a second allocator what
  the first has no memory for, and `fell_back()` says how often: a buffer or a
  budget for a part of a program that goes on when it is used up.
