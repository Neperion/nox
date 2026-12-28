- **Calls through a known procedure pointer are direct in optimized
  builds.** A table of procedures in a constant (`DRIVER.write*(...)`)
  and a procedure given to another (`apply(twice&, x)`) are looked into
  while compiling: the call goes straight to the procedure, or its body
  takes the place of the call, as if it had been called by its name. A
  loop over such calls takes a third to a fifth of the time.
- **A constant can hold a procedure pointer cast to another type, with
  Clang too.** `(*proc(n: u64) -> u32).from(f&)` in a constant was C that
  Clang refused.
