- **`main := proc() -> Result(E, i32)` gives the exit code.** (#386) Its
  number was left out and the program ended with 0, so a tool that
  returned 1 for "something is wrong" looked as if all was well.
  `proc() -> i32` always gave it.
