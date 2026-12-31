- **A page's program has the procedures it gives the page**
  (`extern frame := proc() ...`) also when they are in a file chosen while
  compiling (`import("page.nox" if web else "window.nox")`) and the C
  compiler makes the program. It built without them, so a page stayed
  empty.
