- **A fresh checkout builds in half a minute** instead of two to five
  minutes: the C compiler takes the seed in eight parts at once, and doesn't
  optimize it.
- **`return T{ .x = 1, .y = try f() };` is right with Clang.** When `f` had
  the same result type as the procedure around it, Clang wrote what `f`
  returned over the fields before it. Programs built through C were wrong on
  macOS, and so were programs for WebAssembly and microcontrollers.
- **Two wrong results in optimized programs.** In a procedure with more
  numbers in use than there are registers, `if rows[i].on` could read some
  other row's `bool`, and two choices by a `bool` a call returned in a
  struct (`a if r.on else b`) could read it before the call. The first made
  a compiler built for Windows write other WebAssembly than one for Linux.
