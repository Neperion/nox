- **Programs for a Cortex-M are 8% smaller with `-O small`.** Procedures
  that end alike share the end, a comparison kept as a number needs no
  jump, a large struct is passed and returned where it is, and small
  variables get the short instructions. Debug builds are as much smaller.
- **A 64-bit division takes a Cortex-M3 about 35 instructions.** It took
  some 4,500 in a program built without GCC's library, through Clang too;
  on a Cortex-M0 it takes a seventh of what it did.
