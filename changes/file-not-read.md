- **A command given a file it can't read says which one.** (#113) `nox
  check nothere.nox` says `error: nothere.nox: not found`, and a folder
  `error: src: is a directory`. Both gave the compiler's own error and its
  trace before.
