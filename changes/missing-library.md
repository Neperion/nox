- **A library that isn't there is said to be missing.** `-l NAME`,
  `extern "NAME" ...` or a package's `.link` with a library the linker
  can't find ended with "the C compiler failed on the generated code (this
  is a nox bug)". Now the error names the libraries, also one that was
  found but is for another processor, and says where to put them. The same
  goes for a `--cflag` that the C compiler doesn't have.
- **An import whose methods are called isn't "unused".** `nox check` said so
  of a file that gives a method to a type of another module by its path
  (`shapes.Side.doubled := proc...`) and is imported for nothing else, and
  removing the import, as it advised, broke the program.
