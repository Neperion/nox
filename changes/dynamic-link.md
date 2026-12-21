- **Programs with the C library are linked without the system
  linker.** A native x86-64 Linux build of a program that uses the C
  library now links it with Nox's own linker as well, which writes the
  dynamically linked executable itself (imports, PLT, copy relocations,
  symbol versions, RELRO). It asks the C compiler how it would link
  (`cc -###`) and follows that: the same start-up files, libraries and
  options. Anything it doesn't understand links with the C compiler as
  before (`NOX_LINK_REPORT=1` says why; `NOX_LINK=cc` always does). The
  compiler links itself in about 50 ms instead of 200 ms, and its rebuild
  after an edit takes 0.55 s instead of 0.71 s; the 350,000-line
  benchmark with a call to `puts` rebuilds in 0.18 s instead of 0.32 s,
  in 211 MB instead of 256 MB.
