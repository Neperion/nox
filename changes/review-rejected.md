- **Programs refused for no reason.** A string worked out at compile time by
  a procedure can name the file of `import`; a module or a `namespace` can be
  passed as a compile-time parameter, `proc(m: namespace)`; `require` guards
  work through `std.require` and any other name for it; the value a union
  holds takes `+=` (`u.count += 1`); and a method called `free` that frees
  nothing no longer makes its argument count as freed.
- **Two mistakes the compiler let through.** `x? mut&` on an optional that
  can't be changed, and a typed constant that a float can't hold
  (`N: i32 = 16777217; x: f32 = N;`, which was rounded), are errors.
- **The reference on conversions and names.** What a constant converts to,
  and that `T.size` is the size of the type also when a variant has that
  name.
