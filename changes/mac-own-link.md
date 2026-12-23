- **Programs for Apple silicon are linked by `nox` itself.** A program
  that is all machine code no longer goes through Apple's linker, which
  took most of the time of building one again. It gets what that linker
  gives it, a signature included. The C compiler is still asked once how
  it links (which SDK, which libraries), and links the programs with C
  files; `NOX_LINK=cc` has it link the others too.
