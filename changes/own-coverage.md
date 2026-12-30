- **`--coverage` builds 8 to 35 times faster.** `nox test --coverage` and
  `nox run --coverage` count in Nox's own machine code now: no C compiler is
  needed, and after an edit only what it changed is built again. A small test
  takes 45 ms instead of 346, and 13 after an edit; a program of 110,000 lines
  takes 2 s instead of 72, and 0.3 s after an edit.
- **`--coverage` shows procedures that nothing calls.** They weren't in the
  report, so a file could have 100% with half of its procedures untested. Now
  their lines have never run. Procedures for other systems, and those that ran
  while compiling, are left out.
