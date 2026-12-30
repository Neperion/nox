- **"Who calls this" in the editor is quick, and misses none.** Each file
  that might have a call was checked as a program of its own, 60 of them at
  most; now a few programs that have all of those files are. In the
  compiler's own folder 0.05 to 0.3 seconds instead of 0.4 to 15, and for a
  procedure of the library that is called in many files 0.3 to 1.5 seconds
  instead of 23, with 1 GB of memory instead of 13.
- **The first check of a program takes on what others found.** A test, an
  example or a file opened in the editor that shares files with a program
  checked before no longer has those checked again: for the compiler's 0.1
  seconds instead of 0.5.
- **Quicker answers in the editor:** the search for a name in all files (6 ms
  for each letter instead of 224 in Nox's own folder), what a name in a
  generic procedure stands for (at once instead of 0.8 to 1.2 seconds after
  an edit), and the first colors after the start.
- **A generic procedure used with several types** shows those of its first use
  in the editor, always the same one: it was the one checked first, which
  changed with what was edited.
- **Fixed in the editor, in Nox's own folder:** the open files of the library
  are the ones that programs there import, so what is typed in one counts
  for the others before it is saved.
- **Integers of unusual widths (`u6`, `i48`)** have the color and hover text of
  types in the editor.
