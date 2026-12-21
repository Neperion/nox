- **`nox fmt` keeps types with several array lengths together.**
  `*[][2]*u8`, `[13][4]*str` and `[64][2][8]u8` stay as written. They
  came out as `*[][2]* u8`, `[13][4]* str` and `[64][2][8] u8`, so a file
  already formatted that way changes once. An indexed array value keeps
  its spaces too (`[1, 2, 3][k] * x` lost one).
