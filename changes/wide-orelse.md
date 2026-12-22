- **`x orelse y` no longer overwrites what lies beside a value of 16
  bytes.** Nox's own code generator kept an `i128`, `u128` or a float of
  more than 64 bits from an `orelse` in 8 bytes of memory: in
  `[5, x? orelse -1]`, the 5 could be lost.
