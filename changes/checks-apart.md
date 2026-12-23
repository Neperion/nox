- **First checks on every core.** `nox check` and a build of a large
  program with nothing in the cache yet check it on every core, and a
  native build goes on there to make its code, instead of starting that
  after the check, and puts the program together meanwhile (on Linux and
  macOS). The compiler with an empty cache: checked in 0.49 s instead of
  0.78 s, built in 1.5 s instead of 2.2 s.
- **A method declared twice hides no other mistake.** `nox check` reports a
  second `T.name := ...` by itself, and so one attached to something of a
  file that doesn't load. It could end the check of whatever declaration
  was being looked at then, whose own mistakes went missing, or not be
  reported at all.
