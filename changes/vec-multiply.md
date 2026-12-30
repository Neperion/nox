- **`Vec`s multiply and compare several items at a time on every x86-64.**
  In optimized builds, a product of `Vec(4, i32)`s, `Vec(8, i32)`s or
  vectors of bytes was worked out item by item outside of loops that run on
  vectors, and so were `std.math.vec`'s `min`, `max`, `clamp` and `abs`,
  though every x86-64 can do 16 bytes at once. They do now, `Vec(3, T)`s
  too: `min` of two `Vec(4, f32)`s is one instruction, and takes a quarter
  of the time.
