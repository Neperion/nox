- **WebAssembly and kernel builds are several C files, too**, compiled side
  by side and kept, so an edit compiles only what it changed. A page made
  with the `ui` library is built in 2.4 s instead of 10 with `-O fast`,
  and in 0.4 s after a line is changed instead of 9.7 (0.4 instead of 1.7
  in debug mode); a small kernel is built again in 0.17 s instead of 0.45.
  The page is 9% larger; `-O small`, for the smallest one, makes one file
  as before.
