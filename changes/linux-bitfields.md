- **C headers' bitfields are placed as C does, everywhere but on Windows
  too.** One that came after a smaller plain field, or shared bits with
  one of another type, could be at another place than in C and give the
  struct another size: `struct { char a; unsigned b : 3; char c; }` was 8
  bytes and is 4. (Windows, with Microsoft's rules, was right.)
- A packed C struct may have bitfields that cross from one unit into the
  next. A bitfield, or a typedef of a number, with an `aligned` of its own
  is a compile error where it is used; for the typedef it was ignored.
