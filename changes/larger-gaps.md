- **Queues: `std.Queue` and `std.PriorityQueue`.** A `Queue(T)` gives its
  items first in, first out, and is quick at both ends. A
  `PriorityQueue(P, T)` gives the item with the lowest priority first.
- **Tables as text: `std.csv`.** `csv.parse(Person, a, text)` reads each row
  into a struct, by the names of the columns, and `csv.write(w, people)`
  writes them back. A `Scanner` reads a table of any size a row at a time.
- **Unique ids: `std.uuid`.** `uuid.v7(s)` for rows and files, in the order
  they were made, and `uuid.v4()` for ones that tell nothing.
- **Passwords: `std.crypto.password`.** `password.hash(a, given)` is what to
  keep of a password (Argon2id), `password.verify(a, kept, given)` checks
  one, and `password.key(a, given, salt)` makes a key of one to encrypt
  with. `std.crypto.blake2b`, which it is made of, is there too.
- **Command lines: `--help`, `-j4` and messages that name the option.**
  `cli.parse_or_exit(Options, a, args[1..], "tool [options] <files>"&)` prints
  the help or what is wrong ("unknown option '--ouput': did you mean
  '--output'?") and ends the program. `Options.about`, a list, gives options
  a letter and a text for `--help`. `cli.explain` says a `parse` error in a
  sentence.
- **Breaking: `-x` is an option for `std.cli`.** It was a file named `-x`; for
  one, write `-- -x` or `./-x`. Negative numbers and `-` alone are still
  arguments. `--help` and `-h` give the new error `.help`, unless the struct
  has a field of its own for them.
- `text.strip_prefix("GET "&)` and `strip_suffix`: the rest of a text, or null
  if it doesn't start (or end) so. Bytes and other slices have them too.
- `sort.before(x, y)`: the order that `sort` goes by, for a `less_than` of
  your own.
