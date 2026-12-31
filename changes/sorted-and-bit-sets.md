- **`std.SortedMap(K, V)`, `std.SortedSet(T)` and `std.BitSet`.** (#467) A
  table and a set in the order of their keys, with the nearest key
  (`at_or_after`, `at_or_before`), the entries from a key on
  (`iterator_from`) and both ends (`first`, `last`, `pop_first`, `pop`), and
  a set of small numbers that takes one bit each. Every set, `HashSet` too,
  now has `add_all`, `keep_only`, `remove_all`, `contains_all` and
  `intersects` for what it does with another.
