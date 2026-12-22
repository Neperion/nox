- **Release builds of small and medium programs use every core.** From
  about 1,000 lines on, a program built through C is several C files
  compiled side by side, and an edit compiles again only those it
  changes; before, this started at 2 MB of C (about 20,000 lines). On
  four cores a terminal editor of 3,000 lines builds with `-O safe` in
  2.0 s instead of 4.6 s, and in 0.7 s instead of 4.9 s after an edit. The
  program is as fast and 10 to 20% larger; `-O small` programs under
  2 MB of C stay one file, as small as before, and `NOX_C_UNITS=1` asks
  for one.
