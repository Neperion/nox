- **Smaller f-strings.** `{text}` and `{number}` without a specifier no
  longer bring in the code for widths, bases, groups and signs. A program
  that writes nothing else is up to a quarter smaller, and writes numbers
  10 to 20% faster.
