- **What is in a `namespace { }` is checked like the rest of its file.** A
  mistake in a procedure, constant, type or `static` of a namespace was only
  told once something used it. One that only code left out for the target
  names (`sys := win if builtin.target.os == .windows else posix;`) is left
  out, as such procedures are.
- **More mistakes are told where nothing uses what has them:** in the type
  and value of a `static`, in the types of an `extern` declaration, in what
  is attached to a type (`Shape.LIMIT := ...`) and in the default value of a
  parameter. A wrong default is told once, where it is written, instead of
  at each call that takes it.
- **`extern name := proc...` in a namespace is an error.** It was compiled
  without being exported. So are two procedures exported by one name, which
  ended in a message of the linker or in none at all.
- **A misspelt C type (`c.itn`) says so in declarations too**, instead of
  "not supported yet". And a name that a C header doesn't have is "not
  declared in module 'stdio.h'", not `'<stdio'`.
- **`std.crypto.sha256.Sha256` can be used.** It was "not supported yet".
