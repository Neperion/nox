- **Small programs build in half the time.** The first build of a program
  takes from the cache what the builds of other programs found out about
  the library; the C compiler is asked what it builds for once a day, not
  at every build; and the files that the last build of a program read are
  read at once, not as each import is met. A small program takes 23 ms
  the first time instead of 55 ms, 25 ms after an edit instead of 42 ms,
  and 4 ms when nothing changed instead of 14 ms.
- **Faster linking.** Nox's own linker for Linux looks a name up once for
  each file that uses it, and goes through the files on every core. The
  compiler builds in 0.26 s after an edit instead of 0.32 s.
