- **Kernels are built by Nox itself.** A program for
  `x86_64-freestanding` or `aarch64-freestanding` no longer goes through
  the C compiler, but for its assembly and the link with its linker
  script. Strix, a kernel for x86-64, is built in 0.05 s after a line is
  changed, not in 0.1 s or, with `-O small`, 0.7 to 0.9 s. 128-bit division and
  conversions between floats, which the C compiler leaves to a library
  that a kernel doesn't have, now work there. `--backend c` still builds
  through C, and so does a `--cflag` that asks for something else than
  what Nox's code does, such as `-mno-sse`.
- **Flags that change nothing keep a build fast.** `--cflag
  -fno-strict-aliasing`, `-fwrapv`, `-fPIC` and others that ask what
  Nox's own code does anyway no longer send an optimized build through
  the C compiler.
