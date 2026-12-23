- **First builds of big programs use every core on Windows too.** A
  program with more than 256 KiB of source of its own is checked and
  lowered by several processes at once, as on Linux and macOS: where the
  compiler copies itself there, it starts more of itself on Windows, which
  load the program and take a part of the work. On GitHub's Windows
  machine (4 threads on 2 cores) a first build of the compiler takes 2.5 s
  instead of 2.8 s; with 4 real cores more is gained.
