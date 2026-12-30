- **More mistakes are told instead of "not supported yet"**: `for c: in Color`
  of a type, a module or a procedure, with a note on `Color.variants` and
  `Point.fields`, and `n = u8;` or `n = "a"&;` of a number whose type its
  uses decide.
- **Fixed: a top-level constant hid the real error.** When its value calls a
  procedure with something in it that the compiler doesn't support yet,
  that place is told now, not that the value "must be known while
  compiling".
- **Rebuilds after a new field in a struct that much of the program uses are
  faster**, for the compiler itself by up to a fifth: how types are laid
  out is asked again only for those that hold the edited one, and copies of
  the compiler make only the procedures that changed.
- **Fixed: the address of an empty list after an edit.** When a struct's
  alignment changed, a kept `[]&` of a list of them stayed where it was, at
  an address that the type isn't aligned to.
