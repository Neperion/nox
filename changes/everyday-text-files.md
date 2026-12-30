- **Everyday calls for text and files that programs kept writing
  themselves.** A count of Nox's own code found the same small helpers
  written again and again. `std` now has the missing ones:
  - `items.has(item)`: is this number or this text in the list?
  - `text.replace(a, from, to)`, `text.lines()`, and `collect(a)` on what
    `split`, `tokenize` and `lines` give, for all the parts at once.
  - `text.trim()` and `text.tokenize()` without characters mean white space.
  - `fs.make_dirs`, `fs.copy_file` and `fs.copy_tree`.
  - `c.digit_value(16)` takes the base, and `testing.expect_near` compares
    floats.
  - `path.basename`, `parent`, `stem` and `extension` of a text give text.
- **A slice's methods work on the address of an array.** `names&.join(a,
  ", "&)` was an error for `names: [2]*str`, though the array converts to a
  slice everywhere else.
