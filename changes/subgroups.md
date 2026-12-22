- **Subgroups and a page's video in GPU code.** The invocations of a kernel
  or a fragment shader that a GPU runs in step share what they have without
  memory in between: `gpu.subgroup_add(x)`, `subgroup_max`,
  `subgroup_exclusive_add`, `subgroup_broadcast_first`, `subgroup_shuffle`,
  `quad_swap_x` and the rest of WGSL's, with `gpu.SubgroupIds` for a
  parameter that says which one this is. `gpu.ExternalTexture` is a frame of
  a page's video that a kernel or shader reads (`load`, `sample`) without a
  copy. Kernels can also use `std.mem.zeroes`, and `gpu.dpdx` of a whole
  number is a compile error.
