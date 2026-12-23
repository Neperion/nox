- **The language server's memory no longer grows while you type.** Each
  check of a file kept what it read of the files that one imports, about
  10 MB for a small program and 26 MB for a file of the compiler, so an
  hour of editing could take gigabytes. That is freed with the check now,
  also for files that aren't open in the editor.
