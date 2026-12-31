- **Builds after an edit take about a third less time.** What a build does
  for the files an edit didn't touch is less: globals, tables of procedures
  and the names in the program are taken as the last build made them, and
  most files aren't parsed. In the compiler's own source (224,000 lines) a
  debug build after a small edit takes 53 instead of 84 ms, with `-O safe`
  80 instead of 121 ms.
