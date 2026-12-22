- **`-O safe` rebuilds in a second on x86-64 Linux.** After an edit, Nox's
  own optimizer works only on the procedures the edit reaches; it finds the
  others in the cache, as optimized machine code. The compiler (109,000
  lines) builds itself in 1.1 s after an edit instead of 6.9 s, with the
  same bytes as a build from nothing. That first build got faster too:
  4.6 s instead of 6.9 s, with 1.5 GB of memory instead of 2.5 GB, and
  nothing changes in the programs it makes. `--backend native` does the same
  in the other modes and for Windows, macOS and AArch64.
