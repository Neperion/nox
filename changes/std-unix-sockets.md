- **Unix domain sockets that hand over open files, `os.EventFd`, shared
  mappings** (#93, found while building a Wayland compositor):
  `std.net.unix` has `listen(s, path)`, `connect(s, path)` and `pair(s)`,
  and a `Connection` whose `send(s, bytes, fds)` and
  `receive(s, into, fds)` carry open files with the bytes (SCM_RIGHTS),
  plus `peer_process()`; they work on every `Stream` (on an `Evented`
  loop too). `os.EventFd` wakes a loop from another thread (eventfd on
  Linux, a pipe on macOS and the BSDs), `os.map_shared(h, len, offset)`
  and `os.map_shared_mut` map a file shared (listed by `nox audit` as
  mapped files, U16), and `os.sealed_memory(bytes)` makes a sealed memory
  file on Linux. Windows answers `.unsupported` for the sockets and
  `EventFd` (its AF_UNIX can't carry files).
