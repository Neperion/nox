- **One typo is one error.** A missing `}` was reported again at each
  declaration after it, up to dozens of times; now it is one error, at the
  `{` it is missing from, and the rest of the file is checked as usual. The
  editor keeps its colours and completion there.
- What follows from a line that doesn't parse isn't reported any more: that a
  variable it reads is unused, that a name it declares is missing or not
  exported. "Not supported yet" isn't said beside an error.
- `x = 1;` and `for x in xs` where `x` isn't declared say that `x := 1` and
  `for x: in xs` declare it, once.
