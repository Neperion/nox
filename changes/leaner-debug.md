- **Debug builds have a quarter less code.** A value that is only passed
  on or returned is read where it is, not copied first, memory that is
  written whole isn't filled with zeros before, and a comparison reads
  the memory it asks about. The compiler built in debug mode has 16.4 MB
  of code instead of 21.8 MB on Linux, a program of 30.7 MB instead of
  37.0 MB on Windows, and checks its own source 9% faster. On AArch64 it
  has 13% less code.
