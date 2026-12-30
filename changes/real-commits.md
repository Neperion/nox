- **Programs built again are the same bytes as built from nothing in two
  more cases.** With `-O small`, after an edit that added a procedure to one
  file, procedures of others could keep their blocks joined in another
  order. With `-O safe` and `-O fast`, a call made twice in one procedure
  could be left as two calls. What the programs did was right.
- **After an edit of the library, the program isn't checked again.** An edit
  in `lib/std/str.nox`, `path.nox`, `heap.nox`, `os.nox` or `thread.nox` had
  every file of the program checked. The compiler now builds itself in 0.13
  to 0.19 seconds after one instead of 0.6 to 0.7. (The first edit of a file
  after a build from nothing still makes everything again.)
- **A check after an edit finds the mistakes left by an import that moved into
  a `with` block.** It said that the file is ok where a check from nothing
  says that the name has a value for each type only. And of a call with two
  mistakes, a method that the type doesn't have and an argument, both now
  tell the same one.
