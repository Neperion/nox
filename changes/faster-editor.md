- **`nox check` and the editor only look again at what changed.** Both now
  keep what they found in each file of a program, as builds do, and check
  the files that changed since, and those that use what changed in them.
  They still say exactly what a whole check says, also when there are
  errors. `nox check` on the compiler (100,000 lines) takes 80 ms after an
  edit instead of 560, and 25 ms when nothing changed.
- **The editor answers sooner, with less memory.** Errors show 0.06 s
  after the last keystroke in a small program and 0.09 s in a file of
  12,000 lines, instead of 0.4 and 1.6 s; the names and colors there take
  0.04 s. The open file's own procedures that didn't change aren't
  checked again either, and the library's names are found once.
- **Hover and go to definition inside a generic procedure work in a
  program of several files**: they answered "not resolved" for what
  depends on the type, unless the file was the only one, or the last one
  checked.
