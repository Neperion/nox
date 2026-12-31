- **A file that isn't UTF-8 is checked like any other.** Only "invalid
  UTF-8" was told, of the first such byte, and each check after an edit
  began anew. Now what else is wrong in the program is told beside it, and
  in the compiler's own source a check after an edit takes 26 ms instead
  of 1.0 s.
- **Checks after an edit stay quick with a call that a generic procedure
  refuses** (`std.require` or `compile_error` in its body: `from_bytes(*i32,
  bytes)`). Each began anew while the mistake stayed, and so did the one
  after it was mended: in the compiler's own source these take 14 to 40 ms
  instead of 0.6 s.
- **A debug build after an edit no longer gets slower once a struct has
  changed.** From then on each build compared all types described to the
  debugger with how they were when their modules were last compiled: 121
  instead of 86 ms for the compiler's own source.
