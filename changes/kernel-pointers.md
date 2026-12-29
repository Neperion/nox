- **Structs with pointers in kernels and shaders** (#296): `world := World{
  .map = map, .pool = pool };` in the kernel, then `look(world, at)` or
  `world&.look(at)`, so a kernel's buffers, textures and variables go through
  the procedures it calls together. Nothing of the pointers is left in the
  WGSL. Where they go must be known where the struct is made: one picked by an
  `if`, kept in an array or returned is an error that says so.
- In a kernel, `rows[next(n)][x? orelse next(n)]` works out the first index
  first; the second one came before it when it needed statements of its own.
