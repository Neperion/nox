- **`try` inside a `defer` is an error.** It would return from the middle
  of the cleanup: the native code generator ran out of stack, and through C
  the error ran the same `defer` again. Handle the result there.
- **`x? orelse break @label` is an error when `@label` is a `defer`.** The
  `break` cancels the `defer` and goes on, so the expression had no value.
- **`break @label` cancels the same `defer`s while compiling as in the
  program.** It also cancelled those met later and missed those of the
  blocks around it, so a constant could differ from the same call at run
  time.
- **`f()* = undefined;` calls `f` in `-O fast` and `-O small` too.**
- **`String.replace` and `BigInt` free what they made when memory runs
  out** (`to_string`, `div_trunc`, `div_floor`, `pow`, `shr`, `bit_and`,
  `bit_or`, `bit_xor`).
