- **An edit compiles only what it changed in more programs.** The
  translation of a C header into Nox is kept from one build to the next.
  What is declared inside a `namespace`, procedures with inline assembly
  or an integer of odd size (`u6`), those that use a thread's variable
  (`static.thread`), and those that give a value to `Format.from` were
  compiled again after every edit, and aren't any more. Counting the
  stack that calls need (`builtin.stack_need`) takes a third of the
  time. A Wayland compositor of 49,000 lines is built again 0.15 seconds
  after an edit instead of 0.26.
- **A comment put above a type leaves a program that links.** After such an
  edit a build could end in `no definition of f_write_... to link with`,
  if the type is in a namespace, attached to another or declared in a
  procedure, and an f-string prints one.
