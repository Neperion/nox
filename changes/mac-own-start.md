- **Programs for Apple silicon no longer wait for the C compiler
  either.** Their start, their crash handler and their thread-local
  variables are made by `nox` too, so the C compiler compiles only what
  is C in a program (C files, a header's inline functions) and links it.
