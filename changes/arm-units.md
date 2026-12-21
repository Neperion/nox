- **AArch64 Linux programs rebuild after an edit in a fraction of the
  time.** nox links the debug builds for AArch64 Linux itself, and keeps
  their machine code file by file between builds, as it does for x86-64:
  about 0.2 s instead of 0.6 s for the compiler after a one-line edit.
  Inline assembly in them becomes machine code without the C compiler,
  and `-rpath` no longer sends a program to the C compiler's link.
