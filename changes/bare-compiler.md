- **The compiler for Linux on x86-64 doesn't need the C library.** It is a
  static program, so it runs whichever C library (and version) a system has,
  musl's too, or none at all. It also starts sooner: a build with nothing to
  do takes 1.3 ms instead of 2.0.
- **`std.os.getenv` is faster in programs without the C library.** It
  measured every variable of the environment to find one.
