- **`-O safe` after an edit that adds a line.** Procedures below it with
  checks that can fail are often taken in by those of other files, whose
  machine code said where they were before, so it was made again. Now only
  the line numbers in it are written again. With a line added at the top of
  one of its files, such a build of the compiler itself takes 136 to 217 ms,
  by file, instead of 213 to 539 ms.
- **Files open in a program on Windows are its own.** A program started
  meanwhile (`std.process`) kept each of them open too, until it ended:
  they couldn't be deleted, replaced or run before that. Now they are closed
  to it, as on the other systems.
