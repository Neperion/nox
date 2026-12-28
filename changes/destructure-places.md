- **`(b, x) = (5, 1)` works whatever the types of `b` and `x`.** Assigning
  by destructuring to variables, fields or items that aren't `i32` said
  "not supported yet" for literals. They take the type of what they are
  written to now, as they do in `b = 5`.
- **Mistakes in such an assignment say what is wrong**: a part of another
  type, a constant, a value that can't be changed.
