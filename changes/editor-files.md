- **The editor checks the other open files after a save.** Errors in an open
  file that uses the saved one stayed as they were until something was typed
  there. They are now brought up to date, and the colors with them, also when
  another program changes a file (git, a formatter). A file being edited is
  answered first.
- **Several open files of a large program take far less memory in the
  editor.** The server kept all it knew of each: with 12 files of the
  compiler open, 6.3 GB, now 0.13.
- **Checking one file of a program is quicker after the whole was checked.**
  `nox check net.nox`, `nox test net.nox` and opening `net.nox` in the editor
  start from what the check or the build of a program that imports it found:
  0.1 s instead of 0.5 for a file of the compiler.
- **Fixed: the editor took `builtin.target.libc` as true for every program.**
  It could show errors in a branch that isn't compiled on Linux.
- **Hovering a name in an `export { ... }` list is quick after an edit**: it
  checked all of the program again.
- **A coverage report lists every procedure that never ran.** One was left out
  when the library has another of its name for some other system.
