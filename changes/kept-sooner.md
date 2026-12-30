- **First builds and struct edits of large programs are 5 to 9 % faster** on
  Linux, for the compiler itself: the process that puts the program together
  no longer waits for a core while copies of the compiler use them all.
- **A check or build could hang, very rarely.** The compiler checks a large
  program in copies of its own process. If one of its threads was about to go
  to sleep at the very moment a copy was made, the copy waited for that
  thread, which it doesn't have, for ever.
