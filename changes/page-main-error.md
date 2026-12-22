- **A page's program says why it failed.** When `main` returns an error in
  a program for `wasm32-freestanding`, the error and its error return
  trace are printed on the console, as on the desktop. Before, `main` gave
  the exit code 1 and nothing else.
