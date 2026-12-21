- **`std.mem.bytes_of` reads a read-only slice** (#96): it takes a
  `*[]T` and gives `*[]u8`, as `as_bytes` does for one value. The
  writable form is `mem.mut_bytes_of(items)` (`*mut []T` to `*mut []u8`).
  **Breaking:** code that writes through what `bytes_of` gave gets
  "cannot assign to an immutable value"; call `mut_bytes_of` there.
