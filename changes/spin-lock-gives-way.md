- **`atomic.SpinLock` gives way after a few microseconds.** A thread that
  waits longer sleeps for 50 µs at a time (Linux, Windows, macOS,
  FreeBSD). Before, it kept its processor busy until the lock was free.
  On a computer with one processor, two threads in real time that shared
  the lock, the heap's included, could wait for each other forever.
