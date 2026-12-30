- **No statement disappears from a program without an error.** Code that
  used a `-> compl bool` procedure which called a `-> compl type` one was
  left out of the program: a `println`, an `if`, or the `require` of a
  `with` block, which then let every type through. `-> compl type` now
  works, as `-> type` does, and what the compiler can't do yet is always
  told.
- **Procedures that give back a type.** `proc(P: type) -> type { return
  P.child; }` and the like could make the compiler stop with "stack
  overflow", and two structs given back by the same procedure converted to
  each other as if they were instances of one generic type.
