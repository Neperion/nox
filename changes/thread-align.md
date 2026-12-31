- **On macOS, a `static.thread` variable is aligned as it says.** macOS
  aligns what each thread has of its own to 16 bytes only, whatever the
  program asks for, so one declared `align(64)`, or of a type aligned to
  more than 16 bytes, was often at an address that isn't a multiple of
  that. Nox now places it itself, in its own machine code and in the C it
  writes.
