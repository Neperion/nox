- **After an edit, only what names the edited declaration is compiled
  again, for more kinds of edits.** The worst of them made a large part of a
  program again; now most take little more than a change inside a procedure:
  a method given another parameter (its callers, not those of every method
  of that name), a field added to a struct whose own fields are structs, a C
  header of the program, one more C header imported, a file read by
  `builtin.read_file` (what names something of them, not the program), a
  constant that others see by `using module;`, and one with a name that a
  comment mentions. In the compiler's own sources (one large program of
  many types), a build after a new parameter takes 0.21 s instead of 1.35 s
  (the middle of 20 random ones), after a new method 0.25 s instead of
  1.5 s, and after a new field 0.55 s at worst instead of 1.6 s. A Wayland
  compositor of 50,000 lines is built in 0.1 to 0.15 s instead of 0.65 to
  0.8 s after a C header or a shader changed.
- **WebAssembly: a debug build of a program with an empty struct no longer
  stops the compiler.** It ended with "a slot of a procedure without a
  frame" if a procedure had nothing but such a struct in memory.
