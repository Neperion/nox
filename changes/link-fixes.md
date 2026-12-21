- **C and C++ objects in a debug build link as they should again.** The
  linker for Linux programs in the compiler lost all but the first
  entries of the unwinding tables' index, so a C++ exception ended the
  program; it ran C constructors with priorities in the order they were
  written; and it linked a procedure chosen at start-up (`ifunc`,
  `target_clones`) as if it were one already. Programs with such a
  procedure, or that need the address of a shared library's procedure
  when linking (`-no-pie`), are now linked by the C compiler.
