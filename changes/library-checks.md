- **A quality bar for libraries, and a tool that checks it.** The seventeen
  points that `std`, media, gpu and ui hold themselves to are in
  docs/reference/libraries.md. `nox run tools/library.nox` checks what a
  program can in a library's folder, yours too: comments on public names,
  the format, warnings on each system, imports of other packages' inner
  files, and the files every library has.
