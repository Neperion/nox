- **The first edit of a library file no longer makes the whole program
  again.** A check or a build after an edit of a body in the library that no
  build had met before took as long as one of an empty cache, as nothing
  was known of what the file had shown until then. The compiler after the
  first edit of a body in `std/thread.nox`: a check 0.08 s (was 0.6), a
  debug build 0.19 s (was 1.7), with `-O safe` 0.38 s (was 1.7).
