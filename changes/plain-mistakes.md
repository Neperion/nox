- **Floats can be compile-time arguments**: `scale := proc(k: compl f64, x:
  f64)`, called as `scale(1.5, x)`, and type functions take floats and strings
  too (`Tagged("kg")`). They were refused as "not supported yet".
- **Plain mistakes say what is wrong** where the compiler only said "not
  supported yet": a conversion that doesn't exist (`i32.from("12"&)` names
  `i32.parse`), a type function's missing or extra arguments
  (`List(i32, i32)`), `x: Vec(f32, 4)`, `x: S{ .a = 1 }` and other values
  where a type belongs, members that don't exist (`i32.wrapping.div`), generic
  procedures used as values, `using` of a value, and more. Where a pointer is
  given for a value or a value for a pointer, a note says what to write.
- **A syntax error in an imported file is one error.** The whole file was left
  out, and every name the other files take from it was another error.
- **`T.is.hashable()` and its siblings work in every program.** One that used
  nothing else of the library was refused.
- **`"text".repeat(n)` of a huge `n`** is an error instead of using up the
  memory.
