- **A `switch` in a kernel keeps what its arms write on Direct3D 12.**
  Direct3D's older compiler forgot what an arm between the first and the
  last wrote into an array (`switch kind { .a do { } .b do { rows[1] = 0; }
  .c do { } }`). Its own text of the kernel (`builtin.gpu.Kernel.fxc`) has an
  `if` for each arm there.
