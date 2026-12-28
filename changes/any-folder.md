- **A second checkout of a project builds from what the first one left in
  the cache.** What the compiler keeps of each module was tied to the
  folder it was built in, so a new worktree or a copy of a project was
  compiled from nothing. It is now used in any folder. The compiler
  itself, built in a second folder, takes 1.1 s instead of 4.7 s in debug
  mode, and 1.0 s instead of 3.3 s with `-O fast`.
