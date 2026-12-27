- **`nox build FILE --test` makes the program `nox test` would run.** It runs
  the file's `test...` procedures when you start it: on another machine, in
  a browser (`--target wasm32-wasi`), under a debugger. `--test` was
  accepted before, but did nothing.
