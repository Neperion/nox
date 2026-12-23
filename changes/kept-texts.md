- **The text of an `f"..."` with an `f80` or `f128` is right in a program
  built again.** Optimized for 64-bit ARM Linux, where the C compiler
  makes the code that writes those, a second build could write other bytes
  for the text around the values.
