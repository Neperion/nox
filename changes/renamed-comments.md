- **A thread-local global may have the name of another module's global again on macOS, Windows and AArch64 Linux.** The program could
  fail to link (`Undefined symbols: _nox_tls_g_page_bytes`): an apostrophe in a comment of the C beside the machine code was taken for
  a quote, and the names after it weren't changed to the machine code's.
