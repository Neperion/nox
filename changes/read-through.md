- **A pointer without a value is an error in `p*.x mut&` too.** Where
  `mut&` or a range (`s[..2]`) hands memory out, the variable needs no
  value yet (`buf mut&` fills it), and the compiler skipped that check for
  everything on the way: `p: *mut Point; set(p*.x mut&, 1);` wrote to
  wherever `p` happened to point. Now what leads to the place is checked
  as any other read: a pointer, a slice, an optional, a union, an index, an
  argument. That also catches `p* mut&` of a `p := m&.get_ptr(k)?` after
  `m mut&.put(a, k, v)`, which may have moved what `p` points to, and
  `s.len` of a slice that has no value.
