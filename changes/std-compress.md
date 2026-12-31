- **`std.compress` writes DEFLATE, zlib and gzip data.** (#446)
  `std.compress.gzip.compress(a, bytes)` gives it in memory, and a
  `Compressor` writes it to an `io.Writer` as the data comes; `zlib` and
  `flate` have the same. At its default level it takes a quarter to a half
  of the time of zlib's level 6 for data of the same size or a little
  less, and `.best` gives 3 to 14% less than zlib's level 9.
- **An empty slice takes no memory.** (#446) `a.free(std.mem.empty(T))`
  crashed; now `free` and `realloc` take any empty slice, and `alloc(T, 0)`
  doesn't ask the allocator.
