- **After an edit, a method whose name others have too is followed by its
  type everywhere.** A changed parameter of a method called `new`, `drop` or
  `open` counted for every type with such a method that generic code, a
  constant or a field's default value works with; now only what looks the
  method up on that type is compiled again. In a Wayland compositor of
  50,000 lines such edits take 0.12 s instead of 0.42 s, and the middle one
  of the compiler's own methods 0.20 s instead of 0.24 s. An edit of a
  program that uses C headers takes 3 ms less.
- **`T.decls` is in the right order after an edit.** Two methods that
  changed places in a file kept their old order in what a build after it
  made of `T.decls`, and names attached to a type in several files came by
  their line numbers, whichever file they are in; now they come file by file.
- **A procedure run while compiling divides negative integers as a running
  program does.** `-7 / 2` gave -4 and `-7 % 2` gave 1 there; it is -3 and
  -1. `<<` loses the bits it shifts out there too, where it was an "integer
  overflow" error, and a shift by the type's width or more is an error in
  `>>` as well, where it gave 0.
