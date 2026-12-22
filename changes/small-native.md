- **`-O small` and `-O fast` without a C compiler are as good as with one.**
  With `--backend native` on x86-64, `-O small` makes the compiler 3% larger
  than gcc's `-Os` does (it was 50%) and small programs up to 22%, which run
  in 20% less time than gcc's. `-O fast` programs run about as fast as
  gcc's at `-O3`. Both are built at least seven times faster. (`-O small`
  still goes through the C compiler unless `--backend native` is given.)
- **`-O safe` programs are 9% smaller on x86-64**, and a little faster. Nox's
  own optimizer leaves out writes that nothing reads and copies of what
  isn't read, changes numbers where they are in memory, and passes small
  structs to procedures it takes into their callers.
