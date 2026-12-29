- **A procedure written inside another can't end without its `return` any more.**
  `f := proc(v: i32) -> i32 { if v > 5 { return 7; } };` in a procedure
  compiled, and gave whatever was in the register for `f(1)`; at the top level
  it was an error all along. Fields used after they lost their value
  (`box.list mut&.drop(a);`) are found in such procedures too.
