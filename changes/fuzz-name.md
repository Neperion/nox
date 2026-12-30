- **Fuzzing keeps its inputs under the test's name.** In optimized builds
  of large programs `std.testing.fuzz` without a `.name` sometimes used the
  file's name for the folder in `testdata/fuzz/`, so a later `nox test`
  didn't run the input that had failed. `std.testing.bench` could show the
  wrong name the same way.
