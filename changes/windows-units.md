- **Windows programs are linked by nox.** A debug build for x86-64
  Windows (or any with `--backend native`), on Windows itself or from
  another system with MinGW's gcc, was linked by the C compiler's `ld`.
  Now nox writes the `.exe` itself, as it does for Linux, and keeps each
  file's machine code whole between builds: after an edit only the
  files it touches are compiled again, and the C compiler isn't started
  at all. Rebuilding the compiler for Windows after an edit takes 0.19 s
  instead of 0.76 s from Linux. `NOX_LINK=cc` links with the C compiler
  as before.
