- **An edit rebuild takes unchanged files' machine code whole.** A
  native build that follows an edit found out what the program reaches
  by looking up each of its procedures again, though their machine code
  was kept: 13,900 of them for the compiler. The kept code of each file
  now has with it which procedures its own name and what else they ask
  of the build, so the next build follows numbers and takes the whole
  file's code as it is. The small procedures that write f-strings, 2,400
  in the compiler, are kept too instead of made again in every build.
  Rebuilding the compiler after an edit takes 0.22 s instead of 0.39 s,
  and 200 MB of memory instead of 320 MB. A first build is about a tenth
  faster: it writes what it keeps for later builds while it links.
- **Fixed: "defined twice" for procedures of the same name.** A native
  build of a program with procedures of one name in several files, say
  `open`, and one named `open_2`, failed with "`f_open_2` is defined
  twice ... this is a nox bug". The names in the output now also depend
  only on where each procedure is declared, not on the order in which
  the compiler came to them.
- **Numbers from known `bool`s.** `u8.from(true)`, or of any `bool` the
  compiler knows, said "not supported yet"; now it is 1 or 0, while
  compiling too. A program that made a number from a `bool` only known
  when it runs had that procedure compiled as C; now it is machine code.
