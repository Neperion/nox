- **`a if c else break` works through the C backend.** Where one side of an
  `if` value leaves (`x += k if k < 3 else break;`, `return a if ok else
  return b;`, `else std.panic(...)`), a build through C (`-O fast`,
  `-O small`, `--backend c`) stopped with "invalid use of void expression".
- **An `if` value with a side that leaves has the other side's type**:
  `x := k if k < 3 else continue;` was refused as "incompatible types 'u32'
  and 'Never'".
- **`i32.from(n? orelse 0)` of a `?u32` converts the result**, as
  `i32.from(a if c else b)` does. It was refused, with a note to write the
  `i32.from(...)` that was there.
- **A constant union that holds a union's variant without a payload**
  (`Step{ .level = .low }`) keeps it in code run at compile time, where
  reading it was "value is not initialized at compile time".
- **`nox fmt` keeps the space in `continue @label .variant` and
  `continue @label -n`.** It wrote `@label.variant` and `@label - n`.
