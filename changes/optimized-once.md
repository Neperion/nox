- **First release builds are faster again.** Procedures that are the same
  but for the names in them, as most of what a `List` has is for two kinds
  of pointers, are optimized and turned into machine code once.
- **Rebuilds after a larger edit are faster** where the compiler makes
  copies of itself (Linux, macOS). The procedures an edit changed, a field
  added to a struct that many use, say, are lowered on every core: for the
  compiler itself up to a quarter less time. And what a build keeps for the
  next one is written while the program is linked.
