- **Searches, comparisons and copies of long data are 2 to 4 times as
  fast**, on x86-64 and AArch64: `index_of`, `index_of_scalar` and the last
  of either, `split`, `eq`, `order`, checking UTF-8, JSON's strings, and
  copying and clearing memory in Linux programs without the C library. They
  look at 64 bytes at once. On one machine 4 KB are searched in 62 ns, not
  228. Short texts take as long as before, whatever their length.
- **Taking out one of the first items of a long list is many times as
  fast** on Linux without the C library: moving bytes down by less than 64
  used an instruction that moves them one by one. For the first of 1,000
  `u64`s, 91 ns, not 2,419.
