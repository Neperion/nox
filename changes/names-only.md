- **An edit has only what names the edited declaration compiled again.**
  Editing a procedure's parameters, a constant or a type, or exporting a
  new procedure, had every file checked and compiled again that imports
  the edited one, directly or through others: most of a large program.
  Now it is those that name what changed, however far. In a Wayland
  compositor of 49,000 lines, a debug build after a procedure is given
  another parameter takes 0.14 seconds instead of 0.58, one after a new
  exported procedure 0.12 instead of 0.59. The first edit after a build
  from nothing is as quick as the next ones (the compiler: 0.12 instead
  of 0.39).
