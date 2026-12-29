- **Checks of a program with mistakes look only at what changed.** The
  next check or build of a program with a mistake checked all of it
  again when there had been no check without one, when a build had
  stopped at it, when the mistake was in a generic procedure, or while
  many files were mended one by one. In 100,000 lines that took 470 to
  890 ms, and takes 50 to 160 ms now. The editor shows the mistakes of a
  file after a keystroke in 180 ms instead of 1.2 s while another file
  has one.
