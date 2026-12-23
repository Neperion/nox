- **Release builds for Windows after an edit take a third of the time.**
  With `-O safe` or `-O fast`, procedures that use thread-local data or
  large frames were compiled again in each build, and most other
  modules with them. Rebuilding the compiler on Windows takes 0.16 s
  with `-O safe`, not 0.6 s, and 0.16 s in debug mode, not 0.22 s:
  linking no longer reads the C library's files again in each build.
- **Writing a large file on Windows is several times faster.**
  `std.fs.write_file` and the other ways to write pass the system at
  most 1 MB at a time: 32 MB took 65 ms in one call and take 11 ms.
- **A program is the same whichever build made it.** On Linux and
  Windows, one with `f"..."` strings or with the C library could differ
  in a few bytes between a first build and a later one of the same
  files.
