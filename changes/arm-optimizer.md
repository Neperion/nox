- **Nox's own optimizer makes AArch64 programs too.** `--backend native`
  with `-O safe`, `-O fast` or `-O small` for AArch64 Linux and macOS now
  gets nearly all of it (not yet the loops on vectors): every register
  used, shifted and extended operands, pairs of loads and stores.
  Programs run between 30% fewer and 30% more instructions than gcc's at
  `-O3`, where they ran two to three times as many before (recursion
  still up to three times), and are built six times faster and more: the
  compiler itself in 5 s instead of 78 s. Without `--backend native`,
  optimized AArch64 builds go through the C compiler as before.
- **A thread's own variables cost next to nothing on AArch64 Linux.**
  Machine code asked a procedure of the C file for the address of a
  `static.thread` variable each time; it is three instructions now, in
  debug builds too. A `static.thread` variable of a C library can be used
  there as well.
