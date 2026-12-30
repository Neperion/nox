- **A procedure written inside another can't end without its `return` any more.**
  `f := proc(v: i32) -> i32 { if v > 5 { return 7; } };` in a procedure
  compiled, and gave whatever was in the register for `f(1)`; at the top level
  it was an error all along. Fields used after they lost their value
  (`box.list mut&.drop(a);`) are found in such procedures too.
- **Errors say how it is written in Nox**, where a line is written as other
  languages have it: `let x = 1;`, `x++`, `fn f() { }`, `||`, `nil`, `elif`,
  `for (int i = 0; ..)`, `1 => { }`, `p->a`, `*p`, `(u32)x`, `s == "abc"`,
  `xs.len()`, `xs[-1]`, `P{ a: 1 }`, `[0; 5]`, `if x` for a number or an
  optional, and names of the prelude in a file without
  `using std.prelude;`.
- **Plain mistakes that were "not supported yet" say what is wrong:**
  `static x := 5;` (a static needs a type), `P.new()` where `P` has no `new`,
  `n += 1` on a constant, and types written `u64?`, `Node*` or `u32[4]`.
- **A mistake is told the same way whether one process checks a program or
  several do.** For a file that is wrong whoever uses it, a note named one of
  its uses at some times and not at others.
- **A procedure whose own type calls it** (`f := proc(x: f(1)) { .. };`) is an
  error like others that depend on themselves; it crashed the compiler.
