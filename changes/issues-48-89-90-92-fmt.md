- **A closure can pass on a closure it was given** (#48). A procedure
  literal written inside a procedure that takes a closure parameter may
  give that parameter to another call (`run := proc(i: i32) -> i32 {
  return this.serve(i, g) }`); its environment now travels with the new
  closure. It used to compile and run the forwarded closure with its
  captured locals read as garbage (or crash). The same held for a closure
  that passed on a sibling closure without using a local itself.
- **Comparing two indexed slice items warns** (#89). `s[i] == t[j]`
  compares the items' addresses, since indexing a slice gives a pointer:
  the warning notes `s[i]* == t[j]*` for the values and `s[i]& == t[j]&`
  for addresses compared on purpose (which stays quiet, as does a pointer
  held in a variable).
- **A string literal converts to a C header's `const char *`** (#90).
  `.pName = "main"` for a `?[*]u8` field or parameter works, the literal
  stored with a 0 after it as for a `c.str`. Imported types don't change.
- **A failed `.ok` names the error** (#92). Reading `.ok` of a Result that
  holds an error panics with `access of '.ok', but the Result holds the
  error .not_found` (the error's variant, when its type is a tagged
  union), and reading an inactive variant of any union says which one it
  holds: `access of inactive union variant 'b' (it holds .a)`.
- **`nox fmt` takes directories**, as gofmt and zig fmt do: `nox fmt
  --check compiler lib` formats or checks every `.nox` file under them,
  in name order, leaving out hidden directories (`.git`). It used to
  panic with an integer overflow: `std.fs.read_file` of a directory now
  gives `is_a_directory` (on ext4 a directory's size reads as 2^63 - 1,
  which it tried to allocate), and `ArenaAllocator` returns no memory for
  a size that doesn't fit in a `usize` instead of overflowing.
  `fs.Walker.skip()` leaves out what the directory just given holds.
