- **Items inside a packed struct are written where they should be.** An
  assignment to a field of an item (`h.inners[1].speed = .off`), or by
  taking a tuple apart (`(h.a, h.b) = ..`), was lost or didn't compile when
  the array starts inside a byte, with `--backend c` and on targets that go
  through the C compiler. Loops over such arrays and parts of them
  (`n.name[2..5]`) didn't compile anywhere; now Nox writes their machine
  code itself.
- **A bug of GCC in optimized builds is worked around.** GCC 13 forgets a
  write to the byte that a packed struct's field ends in when that field
  goes over from one byte to the next.
- **`x? mut& orelse null` and `"text" mut&` need no C compiler.** They were
  the last pieces of plain code that still went through it.
