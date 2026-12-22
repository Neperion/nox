- **`[f()].repeat(n)` calls `f` once.** Debug builds on x86-64 and AArch64
  and code run at compile time called it for every item, while a build
  through C called it once, so a program could do different things in
  `-O debug` and `-O fast`.
- **`[x].repeat(9000)` builds at once.** An array filled with a value known
  only when the program runs took the C compiler 7 s.
