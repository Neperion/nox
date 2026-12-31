- **Checks and builds after an edit are faster on Windows.** For a program
  with packages and windows of its own, ui's gallery, `nox check` takes 46
  instead of 61 ms on GitHub's machine, a debug build 60 instead of 84 and
  one with `-O safe` 98 instead of 123. Nox no longer loads Windows' DLLs to
  see what they give, remembers what unchanged files import, and writes what
  it keeps on other threads. On Linux `nox check` of the same program takes
  15 instead of 19 ms.
