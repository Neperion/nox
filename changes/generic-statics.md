- **A `static` in a generic procedure is its instance's own after an edit
  too.** A debug build after an edit could give `counter(u8)` the memory of
  `counter(u64)`'s `static`, and so a wrong program, and two builds of the
  same files could differ in which had which name.
