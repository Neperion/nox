- **A program may call a procedure that a procedure gives back.** With
  `adder := proc(N: usize) -> proc(at: usize) -> usize { return proc(...)
  { ... }; }`, a build of `adder(3)(4)` or `f := adder(3)&` stopped with
  "panic: stack overflow" (not with `--backend c`).
