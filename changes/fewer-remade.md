- **Windows uses every core after an edit that reaches many files.** Since
  the types for GPU textures were added to the library, the processes the
  compiler starts there for the other cores gave up after some edits, and it
  did all the work on one. They also start sooner now, and are told what to
  check. After a new field in a struct that many files use, a debug build of
  the compiler itself takes 712 ms instead of 877 ms, and one with `-O fast`
  1184 ms instead of 1335 ms.
- **`-O fast` and `-O safe` after an edit that adds a line.** Procedures
  below it that pass on their place in the file (`builtin.caller_location()`,
  as `T.from` and `expect` do) were optimized again. Such a build of the
  compiler itself takes 174 ms instead of 242 ms with `-O fast`, and 210 ms
  instead of 286 ms with `-O safe`.
- **Unused imports are told right.** An unused `builtin :=
  import("builtin")` wasn't reported in a file that calls a method such as
  `eq`, and `import("a.nox" if .. else "b.nox")` was reported as unused in a
  file that has it for the methods it adds.
