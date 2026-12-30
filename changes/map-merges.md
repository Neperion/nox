- **Putting the entries of one `HashMap` into another is no longer slow.**
  An iteration went through the table from first to last, which is the order
  of the keys' hashes, so a map filled from it filled from one end, and
  merging large maps took time by the square of their size (four maps of
  184,000 entries: 56 ms instead of 329). An iteration now jumps about in a
  map of more than 192 entries; its order was never promised, and is the
  same from run to run.
