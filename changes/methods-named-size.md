- **A mistake in a method called `size`, `name`, `kind`, `align`, `is` or
  `has` is told by `nox check` and in the editor.** (#NNN) A type has
  something of that name already (`T.size`), so the check looked at that and
  left the method's body out: it said "ok", and only `nox build` gave the
  error.
