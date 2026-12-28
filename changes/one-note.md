- **An error in a generic procedure names one use, always the same.** After
  an edit, `nox check` could print one `note: in ..., used at` more than a
  check from nothing: of two instances with the error that one line leads
  to, it told the one it had checked first. Now it tells the one with the
  shorter way there.
