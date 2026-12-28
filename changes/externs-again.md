- **No false "doesn't match its declaration" after an edit.** A C
  procedure declared by hand that takes a pointer to a struct of its own
  file (`param: *Param`) was called "0 bytes here" when that file hadn't
  changed since the last build and one that imports a C header had. The
  error stayed until the cache was emptied.
