- **`std.regex`: regular expressions, compiled while building** (#97).
  RE2's syntax, matched in time linear in the text over UTF-8 code
  points, with the groups RE2 and Go's regexp give (checked against Go
  on random patterns): `compile`, `is_match`, `find`, `find_at`,
  `captures`, `find_all`, `matches` (an iterator with each match's
  groups) and `replace_all` (`$1`, `${name}`). A pattern in a top-level
  constant, `DATE := regex.must(a, pattern);`, is compiled by the
  compiler: a mistake in it is a build error, and the program starts
  with the compiled pattern as data. `(?i)` uses Unicode's simple case
  folding, from the new `unicode.next_case(cp)`.
- **A top-level constant may allocate** (#97). Code run while compiling
  can call `Allocator.alloc`, `realloc`, `create`, `free`, `destroy` and
  `mem.copy` (with any allocator), so a `List` can grow in it; what the
  constant still points at becomes the program's read-only data, as in
  Zig. It used to stop with "the value of a top-level constant must be
  known while compiling". `==` on unions with payloads and on structs
  works while compiling too.
