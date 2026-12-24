- **`Format.from` checks what its procedure writes to.** One that took
  something else than a `*mut Formatter`, such as a `*mut std.io.Writer`,
  was accepted, and the program crashed when it printed the value. It is
  an error now, which says what the procedure must be.
