- **A struct with a pointer to one that asks for its size is laid out
  right.** In `A := struct { p: *B, n: u32 }; B := struct { b: [A.size]u8 };`
  the pointer got no bytes, so that `A.size` was 4 instead of 16 and what
  was written there overwrote its neighbours. So it was for a pointer with
  `align(N)` to a struct that points back (`next: align(16) *Self`).
- **Checks and debug builds after an edit read fewer files.** The fields of
  types that an edited file only points to aren't worked out any more, and
  how a debugger sees them comes from the last build. After an edit in
  a file in the middle of the compiler `nox check` takes 16 to 21 instead
  of 27 to 32 ms, and most debug builds about 13 ms less.
