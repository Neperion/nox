- **`std.com` calls COM and WinRT objects by their methods' names.**
  `try com.call(list, "GetCount", (n mut&,))` with the interfaces of
  Windows' own C headers: checked while compiling, with a failed HRESULT as
  the error. Also `create`, `query`, `release`, `factory` for WinRT's
  classes, and WinRT's text. Nothing is retained or released behind the
  program. `std.Error` has a new variant for it, `com`.
- **`std.objc` sends messages to Objective-C objects**, macOS's
  frameworks: `objc.send(f64, screen, "backingScaleFactor", ())`. In debug
  and safe builds a type that isn't the method's stops the program and
  says which. It also makes classes and blocks from Nox procedures.
  `std.Error` has a new variant for it, `objc`.
- **`const` structs and arrays of numbers in C headers are constants with
  their value**, such as the ids that Windows' `DEFINE_GUID` writes after
  `#define INITGUID`: they need no library any more.
- **`f((), x)` passes `()` as a type to a procedure of a `with` block**, as
  `f((i32, bool), x)` already did.
- **Three compiler bugs are fixed**: a stack overflow after checking a
  procedure whose return type a type function gives, a type named after the
  type function that only returned it, and an f-string for `panic` in a
  `proc.inline`, which failed in the C compiler with `--backend c`.
