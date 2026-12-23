- **Programs for Apple silicon are linked by `nox` itself**, those with C
  files too. They no longer go through Apple's linker, which took most of
  the time of building one again, and get what that linker gives them, a
  signature included. The C compiler is still asked once how it links
  (which SDK, which libraries), and links what `nox` can't (Objective-C's
  objects, static libraries); `NOX_LINK=cc` has it link the others too.
