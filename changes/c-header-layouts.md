- **C headers' `#pragma pack`, `packed` and `aligned` are followed.** They
  were ignored, so a struct they apply to had another size or its fields
  at other places than in C: 276 of the types in `windows.h`, such as
  `BITMAPFILEHEADER` (14 bytes, it was 16) and `WAVEFORMATEX`, and any
  packed file or network format in a header. A program that worked around
  it by hand must take that out.
- **`struct.ordered` and `union.raw` take no arguments**, and giving them
  one is an error: `struct.ordered(2)` was read as `struct.ordered`.
