- **An edit rechecks only the files it changed.** A native build that
  follows an edit skipped the check of unchanged files, but not of those
  with a procedure that takes a `Stream` or that uses atomic operations:
  two warnings (a call that blocks the thread, a store and a load that
  may swap) look across files, so they read those files again each time.
  The cache now keeps what these warnings found in each file, and asks
  again only about the changed ones; if one of them now warns, everything
  is checked, so the messages are those of a whole check. Rebuilding the
  compiler after an edit checks 1 of its 73 files instead of 11 and takes
  0.40 s instead of 0.55 s. Machine code of a procedure that uses a type
  declared inside another procedure is now reused too.
