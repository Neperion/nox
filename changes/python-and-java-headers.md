- **`Python.h` and `jni.h` can be imported.** A macro whose parameter is
  named like a Nox type (`str` in `Python.h`) stopped the whole import, and
  so did a struct with a pointer to a procedure that takes a `va_list`
  (Java's `JNINativeInterface_`): that field is now a plain address
  (`?[*mut]u8`), and the struct's other procedures can be called.
