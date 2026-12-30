- **Fuzzing keeps its inputs under the test's name.** In optimized builds
  of large programs `std.testing.fuzz` without a `.name` sometimes used the
  file's name for the folder in `testdata/fuzz/`, so a later `nox test`
  didn't run the input that had failed. `std.testing.bench` could show the
  wrong name the same way.
- **Call stacks have names in `-O small` programs on macOS through C.** The
  C compiler took the symbols away that `builtin.call_stack` finds
  procedures by there, so leak reports showed wrong or no names. A program
  that uses it keeps its symbols.
