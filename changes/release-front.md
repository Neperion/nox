- **Release builds take a fifth less time, and make smaller, faster
  programs.** The C that `nox` writes for `-O safe`, `-O fast` and `-O
  small` has less for the C compiler to do: a `for` loop is a plain
  counted loop, a procedure's `defer`s are written once rather than at
  each `return`, and a union's variant is compared as it is stored. What
  `nox` does itself uses every core. On four cores the compiler (109,000
  lines) builds from nothing in 43 s instead of 55 s, and in 2.7 s
  instead of 3.2 s after an edit. Programs of a few thousand lines are 5
  to 8% smaller, and most are a little faster (the compiler 5 to 15%).
- **Short copies are quick in optimized Linux programs without the C
  library.** They used an instruction that takes as long to start as to
  copy a kilobyte; formatting text is 10 to 20% faster.
