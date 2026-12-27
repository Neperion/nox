- **A `String` can be a global**: `static name: String = .{ };` (or a
  struct with a `String` in it) was refused with "the value of a static
  must be known while compiling", where an empty `List` was fine.
