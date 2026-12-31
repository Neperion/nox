- **Numbers without a written type can be swapped and unpacked.** (#NNN)
  `a := 0; b := 1; (a, b) = (b, a + b);` was "not supported yet", and so
  was `(c:, d:) = (a, b)`. A local can also be declared with the type of
  another value: `last: items.type = [6, 7];`, and a `static` of a
  procedure takes its value's type as one at the top level does:
  `static seen := Seen{ .count = 1 };`, `static odd: [.]i32 = [1, 3];`.
- **Clear errors instead of "not supported yet".** (#NNN) For a procedure
  given to a parameter with other types than it asks for, or none
  (`std.sort.sort_by(v, proc(a: *u32, ...) ...)`), default values and
  compile-time parameters of a procedure made in a procedure,
  `[0].repeat(n)` of more than 16,777,216 items, `cat` with an array that
  isn't written out, `?proc()` as the type of a variable (a field of type
  `proc()` now points to `*proc()`), giving a new value to a name that
  stands for a procedure or a type, `static T.x`, and the size of a number
  whose type isn't decided yet. A `proc(x:) -> { ... }` can also be given
  where one with a calling convention is expected.
