- **`std.heap.allocator` uses again what another thread freed.** A program
  in which one thread allocates and another one frees (messages, pictures,
  jobs) could grow with every block, for ever: the freed blocks stayed with
  the thread that freed them, and the other one looked for them in two of
  the 64 places only. Two million blocks of 1 KB, 64 of them in use at a
  time, took 2 GB; now 2 MB.
