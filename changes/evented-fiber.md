- **`std.stream.Evented` starts on a Windows thread that is a fiber
  already**, because the program or a library of it made it one: it
  panicked. It leaves the thread as it found it.
