- **Small programs that use the C library crashed at the start.** With
  `-O small`, on ARM Linux (any program) and on x86-64 (the very smallest):
  Linux told the program's loader a wrong place for its headers.
- **Calls on array literals.** `[0].repeat(32)&`, `[1, 2].cat([3])&` and a
  constant `KEY := [7].repeat(4);` are arrays like any literal. They were
  "not supported yet" outside a declaration with a type.
- **Clearer errors** for a local that changes where a constant is needed
  (`Row(i32, count)` said that `count` was undeclared) and for a pointer to
  a string where C wants its own (`puts("hi"&)`), and a warning for an
  f-string or `print` that shows the address of an array of bytes.
- **Faster arithmetic on big numbers.** A sum that carries on from the one
  before is one instruction: multiplying long numbers limb by limb takes
  half the time in `-O fast`.
