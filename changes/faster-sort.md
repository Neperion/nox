- **`std.sort` is 2 to 3 times faster on items in no order**, and more than
  ten times on those that are in order already, or the other way round.
  Many equal items are sorted faster too. Items larger than 32 bytes gain
  less.
- **Loops are up to 30% faster on ARM** in `-O safe` and `-O fast` programs:
  those over structs of two to four fields, over numbers made half or twice as
  wide, over neighbours (`out[o]`, `out[o + 1]`), and those whose variables
  are made from each other.
- **Loops over two items of one array are up to 25% faster**: what is written
  to one field no longer makes the program read another field again.
- **Builds on Windows keep what they compiled also when a virus scanner looks
  at it just then.** The cache's new file couldn't get its name as long as
  the scanner had it open, and was given up: the next build compiled some
  procedures again that nothing had changed.
