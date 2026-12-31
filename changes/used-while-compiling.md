- **`nox check` no longer ends with "stack overflow" for some programs.**
  A program where a procedure that runs while compiling (`-> compl bool`,
  as in `builtin.require(fits(T), ...)`) called a generic one was checked,
  and then the compiler overflowed its stack as it wrote down what it had
  checked for the next time.
- **`import("std.nox")` is no longer called unused where only its methods
  are used.** A file that called `name.eq(...)` and nothing named `std.` was
  told to remove the import, and didn't compile without it.
