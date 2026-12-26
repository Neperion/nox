- **A debug build of firmware compiles only the C file that an edit
  changed.** The program's C was one file for a microcontroller. Roost, a
  small system for a Cortex-M3, is built in 0.26 s after a line is changed
  instead of 0.68 s, and in 0.65 s from nothing instead of 1.1 s. It takes
  as much flash as before.
