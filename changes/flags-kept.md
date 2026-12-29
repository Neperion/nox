- **A choice between two places in a global of a C file, or in a
  thread's own (`static.thread`), could give the wrong one.** On x86-64,
  in a program linked with the C library and optimized (`-O safe`,
  `fast`, `small`): `p := table.b mut& if x > 9 else table.c mut&`. The
  same for variables aligned to more than 16 bytes.
