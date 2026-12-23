- **A procedure written in a default is one procedure.** The one in
  `f: *proc(v: i64) -> i64 = proc(v: i64) -> i64 { ... }&` was made again for
  each literal or call that left `f` out, so that two of them had different
  addresses, and building the same program twice could give two different
  files.
