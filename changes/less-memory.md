- **Release builds take half to a quarter of the memory.** The optimizer
  no longer holds on to every procedure until the last one is done: with
  `-O safe`, a 350,000-line program takes 0.5 GB instead of 2.2 GB, and
  the compiler itself 0.7 GB instead of 1.2 GB. They are a little faster
  too.
