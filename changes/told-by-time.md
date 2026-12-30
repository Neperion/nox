- **A check after an edit no longer reads the files that didn't change.** A
  file is known to be as it was by its size and the time that the system
  notes for every change of it, which programs can't set (`cp -p` and
  archives set another). The compiler checked again with nothing changed
  takes 1.6 ms instead of 5.7, on Linux.
- **More files stay unparsed after an edit**: those that declare C
  procedures, import C headers or packages, or have namespaces; and while a
  mistake stays in the program, all that have none.
- **An error in a namespace that only code for another system names** was
  told from the second check on, beside another mistake. As in the first, it
  isn't.
