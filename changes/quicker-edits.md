- **Rebuilds after an edit are quicker.** A debug build of the compiler
  itself (200,000 lines) after an edit in one procedure takes 135 ms instead
  of 154 ms on Linux, `nox check` 53 ms instead of 60 ms, and a build with
  `-O fast` 262 ms instead of 276 ms: what the file and the library attach
  to their types is only looked up when something asks for that name, and a
  large program is linked straight into the file of the one before.
- **`std.hash.bytes` is faster for long data.** More than 96 bytes are
  hashed at almost twice the speed (13 GB/s where it was 7), on every
  system. Their hashes are other numbers than before; those of up to
  96 bytes are the same.
- **What is attached to a type by a path is checked like the rest.**
  `types.Point.x := ..` where `Point` has a field `x`, `types.Point.y: i32;`
  without a value and a name attached to something that isn't a type were
  only errors when the type was written as a single name.
