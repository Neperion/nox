- **Windows builds are quick after an edit again.** A procedure of the
  library with inline assembly (the copy of long blocks) went to the C
  compiler on Windows, and with it every program there lost the reuse of
  its unchanged modules. Inline assembly is machine code made by Nox on
  Windows too now: the compiler's own Windows program is built again after
  an edit in 0.27 s instead of 0.68 s.
- **`std.fs.stat` asks Windows once.** It went through the C library, which
  opens and closes each file; `Stat.modified` also has the exact time now
  (in steps of 100 ns), not the whole second.
