- **The Cortex-M0 and M0+ are built by Nox itself too.** So is everything
  for `--cpu cortex-m0`, `cortex-m0plus` and `cortex-m1`, in every mode.
  Their 32-bit division, which the processor lacks, is assembly now and
  takes fewer instructions, also in a program built through C.
- **128-bit division links on a Cortex-M0.** A program built with Clang alone,
  without GCC's library, stopped at "no definition of __clzsi2 to link with".
