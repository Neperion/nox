- **Large blocks of memory don't get in each other's way.** `std.heap.allocator`
  put every block of more than 64 KiB at the start of a page, and those that a
  loop goes over together, such as the arrays of a sparse matrix, competed for
  the same places of the processor's caches. Now each begins elsewhere in its
  first page, where that takes no more memory. Multiplying a sparse matrix of
  40 to 100 MB by a vector takes a half to three quarters of the time.
