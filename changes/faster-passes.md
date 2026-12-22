- **Optimized programs know their constants.** Nox's own optimizer takes
  the value of a named constant (`LIMIT := other.LIMIT`), of a field of a
  constant struct or of an item of a constant array, where before the
  program read it from memory each time.
- **Release builds take 9% less time.** The optimizer doesn't go over a
  procedure again when what it changed can't lead to more, and looks up
  what is in memory with less work: the compiler builds itself with
  `-O safe` in 4.55 s instead of 5.0 s.
