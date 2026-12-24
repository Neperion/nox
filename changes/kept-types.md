- **Types of one name aren't mixed up after an edit.** A build that takes
  procedures from an earlier one found a type again by its file and name. So
  `X.Node` and `Y.Node` of one file, `List(i32).Node` and `List(f32).Node`
  where the type function declares `Node`, or `List(struct { v: i32 })` in a
  body after its field became an `f32`, could be taken for one another: the
  program printed an `f32` as an `i32`, or didn't link ("no definition of
  f_List_struct__append_..."). Each is now found by what declares it, and
  one without a name by its place and the text around it.
- **Programs with top-level assembly or GPU kernels build after a check of
  the same files.** What `builtin.assemble` and `builtin.set_runtime_safety`
  at the top of a file gave the program was lost when the file was as it was
  at the last build or `nox check` ("no definition of ... to link with", or
  checks where the file turned them off). A kernel whose buffer holds a
  `union.tag(u32)` of another file could be refused ("whose tag is a 'u8'"),
  also in a first build.
