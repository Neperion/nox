- **`std.jobs` shares short loops.** `pool.each` takes no memory and no lock
  for each part of its loop, and a worker looks for more to do for a moment
  before it sleeps. Sharing 50 microseconds of work between four threads
  took 116 microseconds and takes 21.
