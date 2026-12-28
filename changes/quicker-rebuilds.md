- **Rebuilds after a change that much depends on take half the time.** When
  a struct that many files use gets another field, those files are compiled
  again on every core, and so was what they call in unchanged files and in
  the library, more than once. Now only what changed is: such an edit of
  the compiler (196,000 lines) takes 0.62 s instead of 1.17 s in a debug
  build, and 1.03 s instead of 1.49 s with `-O fast`. Going back to a state
  that was built before, as when switching branches, takes 0.6 s instead of
  1.3 s.
