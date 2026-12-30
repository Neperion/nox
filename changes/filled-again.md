- **A value filled in again can be used.** A procedure that sets
  `p* = undefined;` and then gives `p*` a whole new value, with no `return`
  or `try` in between, leaves the caller's variable usable. It was an error
  to read it. A procedure that fills it only sometimes still leaves it
  undefined.
