- **Programs leave out what they can't reach through an interface.** A
  program that read a file through `std.Stream` also had the procedures
  for sockets, name lookups, processes and folders, since the stream's
  table names them all. Now a procedure that only a table names is
  compiled if some code reads its field. A word counter's debug build is
  401 KB instead of 682 KB, its `-O safe` build 248 KB instead of 367 KB
  and a third faster to build. It works for your own structs of
  procedures too, and changes nothing a program does.
