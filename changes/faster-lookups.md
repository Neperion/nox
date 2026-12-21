- **Faster hash maps and string hashing.** `std.HashMap` keeps 7 bits
  of each key's hash in its slot, so a lookup compares only the keys
  whose bits match instead of every key it passes. `std.hash.bytes`
  hashes as wyhash does: a key of up to 16 bytes takes two multiplies
  instead of a chain of four to six, a long one 16 bytes per step. Its
  values are different, so a map's iteration order is too (it never
  was promised). `[]T.index_of` compares a place only when its first
  item matches. In the compiler: a lazily parsed body's text is searched
  for `undefined` once instead of at every call, for every parameter;
  the linker looks each symbol up once instead of at every relocation;
  names' keys are formatted straight into their lists. `nox check` of
  the compiler takes 0.53 s instead of 0.59 s, and its edit rebuild
  0.47 s instead of 0.51 s (12% fewer instructions).
