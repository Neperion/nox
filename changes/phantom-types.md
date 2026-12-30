- **A generic type's parameter tells its instances apart even when no field
  shows it.** With `Length := proc(unit: compl Unit) -> type { return struct {
  value: f64 }; };`, a `Length(.feet)` was taken where a `Length(.metres)` is
  asked for, silently, as both have the same fields. It is an error now, as it
  is for types whose fields differ.
- **A generic procedure takes a pointer to a procedure.** `with T: type, U:
  type { through := proc(x: T, f: *proc(T) -> U) -> U { ... } }` finds `T` and
  `U` from the procedure given for `f`. Every such call said that no instance
  matches, also with a `*proc(i32) -> i32` that names no parameter.
