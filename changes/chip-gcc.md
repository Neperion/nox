- **Microcontroller programs build with GCC again.** With `--cc
  arm-none-eabi-gcc`, a build for a Cortex-M ended with "the native code
  generator needs a C compiler with _Float16", which GCC doesn't have there
  and nothing needed.
