- **The build after a mistake of the compiler really starts from nothing.**
  After a second stop of the compiler in the same program, now and then the
  next build still used what was kept before it: the mark that tells the
  two apart was made of bytes that aren't text, and could look the same.
