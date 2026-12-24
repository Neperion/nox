- **`-O fast` without a C compiler is as good as with one.** On x86-64 its
  programs run about as fast as through gcc at `-O3`, and are built at
  least seven times faster.
- **`-O safe` programs are 9% smaller on x86-64**, and a little faster. Nox's
  own optimizer leaves out writes that nothing reads and copies of what
  isn't read, changes numbers where they are in memory, and passes small
  structs to procedures it takes into their callers.
