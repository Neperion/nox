- **Firmware that sizes its stacks with `builtin.stack_need` is built in
  less than half the time.** Its C was compiled three times in a row, twice
  to measure the stacks and once for the program. Now what was measured is
  the program, and the second round begins with the first, with the last
  build's answers. Roost, a small system for a Cortex-M3, is built in
  0.75 s after a line is changed instead of 1.8 s, with `-O small` in 1.0 s
  instead of 2.5 s and with `-O safe` in 2 s instead of 5 s.
- **`builtin.stack_need(f&)` known while compiling is measured in the
  program that has it.** The second measuring, of the program made with the
  answers of the first, measured nothing, so an optimizing C compiler that
  inlined differently then could have made a procedure need more than its
  stack has.
- **`nox size` of a program that asks `builtin.stack_need(f&)` while
  compiling works.** It said that the C compiler has no `-fstack-usage`.
- **Firmware links with LLVM's newer linkers.** The linker script that a
  build writes from a Cortex-M chip's memory stopped LLD 19 and later
  ("`:` expected, but got `&`").
- **A C compiler without its linker says so.** Clang without LLD, which it
  needs for a microcontroller, was reported as a bug of Nox.
