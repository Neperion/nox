- **Programs that reach C through a computed import build twice as fast
  after an edit.** A program whose only C is in a file that a value
  chooses (`import("sdl.nox" if desktop else "web.nox")`) was loaded and
  checked twice at every build; now only at its first. The gallery of the
  ui library is built again in 0.05 seconds instead of 0.09.
- **A program whose last use of C goes away is built without the C
  library again.** If a computed import read `builtin.target.libc`, an
  edit rebuild could go on linking it, and choose the file for it, where
  a build from nothing did not.
- **A mistake is reported twice as fast in a large program.** `nox check`
  and `nox build` after an edit with an error in it take 0.06 seconds in
  a Wayland compositor of 49,000 lines, not 0.14.
