- **Web pages are smaller and faster.** In WebAssembly made by Nox itself
  a slice, a text, an optional or a small struct is now passed to a
  procedure, and given back by it, as its one to four numbers, not
  through memory; small numbers are masked only where they need it; and
  procedures nothing calls any more are left out of a program without
  debug information. The Nox compiler built for WASI with `-O small` is
  29% smaller (7.47 to 5.32 MB) and checks its own source in 1.64 s
  instead of 2.18 s in Node. What JavaScript sees of exports and imports
  is as it was.
- **An empty text is no longer "nothing" in a web page.** Where `""&` was
  the only constant of its file, optimized builds gave it the address 0,
  and an optional pointer to it (`?*str`) read as `null`.
