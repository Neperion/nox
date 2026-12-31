- **A file that isn't UTF-8 is checked like any other.** Only "invalid
  UTF-8" was told, of the first such byte, and each check after an edit
  began anew. Now what else is wrong in the program is told beside it, and
  in the compiler's own source a check after an edit takes 26 ms instead
  of 1.0 s.
