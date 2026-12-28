- **Firmware is built by Nox itself.** A program for `arm-freestanding`
  with `--cpu cortex-m3`, `cortex-m4`, `cortex-m7` or `cortex-m33` no longer
  goes through the C compiler, but for the start-up code, its own C files
  and the settings of the link. Roost, a small system for a Cortex-M3, is
  built in 0.05 s after a line is changed, not in 0.15 to 0.3 s or, with
  `-O small`, 0.6 s. Its flash is as large as through Clang with `-O small`
  (11.2 KiB) and a seventh larger in a debug build. A program that asks
  `builtin.stack_need(f&)` while compiling is made once after an edit that
  leaves the answers as they were. Floats still go where the C compiler
  puts them for these names: with `--cflag -mfloat-abi=softfp` the FPU of a
  Cortex-M4, M7 or M33 computes them. `--backend c` still builds through C,
  and so do the other processors, `-mfloat-abi=hard` and flags that ask for
  something else than what Nox's code does.
- **A 64-bit constant reaches the `..` of a C function whole.** In
  programs built through C, one that fits 32 bits, such as `i64.from(-5)` for
  `printf`, was passed as an `int`: C could print another number, and on a
  32-bit target it read the arguments after it from the wrong place.
