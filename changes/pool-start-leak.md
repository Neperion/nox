- **`std.jobs.Pool.start` frees everything when it fails.** The list of its
  threads was left behind when the first of them couldn't start.
