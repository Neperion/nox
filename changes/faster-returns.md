- **Returns are faster in optimized programs on x86-64.** A procedure's end
  restored the stack through a register just read back from memory, so
  that many returns in a row each waited for the one before. A recursive
  Fibonacci takes 0.18 s instead of 0.30 s, as with gcc, and the compiler
  itself is 3 to 5% faster.
- **Loops keep fewer addresses in registers.** An address a few bytes from
  another stays where it is used, as part of the instruction, and work
  that two places of a loop share is done once after it moved out of it.
