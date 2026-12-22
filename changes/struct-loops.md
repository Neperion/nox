- **Loops over structs are up to 3.8 times faster.** In programs optimized
  by Nox itself, `for p in points { if p.x * p.x + p.y * p.y + p.z * p.z <
  size { n += 1 } }` works on four points at once, on x86-64 and AArch64:
  the numbers of several structs are sorted by field, and put back in
  their order where all fields are written. Of 15 loops over points,
  pixels, complex numbers and larger structs, most took 1.2 to 3 times as
  long as through gcc at `-O3`; now 9 are faster than that, and one takes
  more than 15% longer.
- **`and`, `or` and `else if` in a loop no longer keep it off vectors.**
  `if c > low and c < high or c == '_' { n += 1 }` is one question for 16
  characters at once.
