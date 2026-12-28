- **`-O safe` asks nothing after `n % 10` that is known.** What is left of
  a division by a constant is less than that constant, so
  `DIGITS[n % 10]`, `table[hash % 1009]` and `u8.from(n % 100)` have no
  check any more, and `items[n % items.len]` only asks whether there are
  items at all.
- **`n % 3 == 0` takes no division in optimized builds.** A product and a
  comparison tell whether something is a multiple of a constant, or leaves
  1. Loops that ask it take a half to a third of the time.
