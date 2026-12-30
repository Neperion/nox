- **Three wrong results of kernels on Direct3D 12 are gone.** They came from
  Direct3D's older compiler, whose text (`builtin.gpu.Kernel.fxc`) goes
  around them now. It forgot what a `switch` arm between the first and the
  last wrote into an array (`switch kind { .a do { } .b do { rows[1] = 0; }
  .c do { } }`). It read item 0 at a checked index with only one bit that
  can be set, in debug and `-O safe` builds (`data[x & 2]`). And it did the
  same with `data[x & 2 if ok else 0]` in every build.
