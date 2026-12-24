- **C files on the command line are compiled once.** `nox build app.nox
  sqlite3.c` compiled the C file again in every build; its object is now
  kept until the file, a header it includes, the C compiler or its flags
  change. With SQLite a build after an edit of the Nox code takes 0.08 s
  instead of 4.3 s. Those that do need compiling are compiled side by
  side, while the Nox code is.
