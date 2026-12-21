- **An edit rebuild no longer looks at each unchanged procedure.** A
  native build that follows an edit found out what the program reaches
  by looking up each of its procedures again, though their machine code
  was kept: 13,900 of them for the compiler. The kept code of each file
  now has with it which procedures its own name and what else they ask
  of the build, so the next build follows numbers and takes the whole
  file's code as it is. Rebuilding the compiler after an edit takes
  0.25 s instead of 0.40 s, and 220 MB of memory instead of 318 MB.
- **Fixed: "defined twice" for procedures of the same name.** A native
  build of a program with procedures of one name in several files, say
  `open`, and one named `open_2`, failed with "`f_open_2` is defined
  twice ... this is a nox bug". The names in the output now also depend
  only on where each procedure is declared, not on the order in which
  the compiler came to them.
