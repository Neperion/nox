- **`nox check` and the editor only look again at what changed.** Both now
  keep what they found in each file of a program, as builds do, and check
  the files that changed since, and those that use what changed in them.
  They still say exactly what a whole check says, also when there are
  errors. `nox check` on the compiler (100,000 lines) takes 80 ms after an
  edit instead of 560, and 25 ms when nothing changed.
- **The editor answers sooner, with less memory.** Errors show after a
  pause of 0.2 to 0.4 s in typing instead of always 0.4 s, and the check
  that follows is the short one above: in the compiler's largest files
  they show 0.35 to 0.45 s after a change instead of 1.6, and hover right
  after a change answers in 0.15 to 0.25 s instead of 1.2. With four of
  those files open the server needs 775 MB instead of 1,400.
- **Hover and go to definition inside a generic procedure work in a
  program of several files**: they answered "not resolved" for what
  depends on the type, unless the file was the only one, or the last one
  checked.
