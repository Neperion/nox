- **Release builds after an edit take what the edit left as it was.** A
  build with `-O safe` or `-O fast` keeps the machine code of each module
  and takes it whole the next time, as debug builds do, unless something
  that was compiled into it has changed. The compiler itself builds in
  0.16 s with `-O safe` after an edit instead of 0.58 s, and from nothing
  in the time it did before.
