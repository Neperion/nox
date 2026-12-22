- **Loops over arrays run on vectors on AArch64 too.** With `--backend
  native`, `-O safe` and `-O fast` programs for AArch64 do several turns of
  such a loop at once, as those for x86-64 do. It takes 3 to 12 times fewer
  instructions: a picture blurred 12, a sum of `u32`s 4, a 4x4 matrix
  product 2.6. Arrays of structs and tables with rows and columns take
  fewer in every loop, on x86-64 too, as their addresses go up by a
  constant instead of being reckoned anew.
