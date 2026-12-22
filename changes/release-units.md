- **Release builds again after an edit compile less C.** In an optimized
  build of a large program (over 2 MB of C), a procedure that was edited
  moves to a small C file of its own, with those around it, and the
  places that failed checks name are in a file apart, so a line added
  doesn't change the C of what is below it. The compiler built with
  `-O safe` after a second edit of a procedure takes 3.3 s instead of 10
  to 18 s, on four cores; the first build takes as long as before, and
  the program is as fast and 7% larger. Adding a line above a generic
  procedure, or a field to a struct, no longer renames them in the C.
