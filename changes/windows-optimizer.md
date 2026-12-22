- **Nox's own optimizer makes Windows programs too.** `--backend native`
  with `-O safe`, `-O fast` or `-O small` for x86-64 Windows now gets all
  of it: values in registers by Windows' calling convention, 128-bit
  integers, vectors, structs passed by address read where they came. The
  programs are as fast as gcc's or faster, and a program of 3,000 lines is
  built in 0.34 s instead of 2.3 s. Without `--backend native`, optimized
  Windows builds go through the C compiler as before.
- **A thread's own variables cost next to nothing on Windows.** Machine code
  asked a procedure of the C file for the address of a `static.thread`
  variable each time, and passing on an error reads one. They are the
  program image's own thread-local data now, a few loads away, in debug
  builds too: optimized, counting words went from 120 to 29 ms.
- **Over-aligned `static.thread` variables are aligned on Windows.** With a
  gcc that uses Windows' own thread-local data (16 and later), one aligned
  to more than 16 bytes lay wherever Windows put the thread's data when Nox
  linked the program itself. Nox's linker says what alignment it needs now.
