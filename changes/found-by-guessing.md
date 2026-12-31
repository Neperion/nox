- **Errors say how Nox does what other languages call by another name.**
  `list.push(x)`, `std.time.now()`, `std.fmt.format`, `x.unwrap()`,
  `@intCast(x)`, `for x: in list`, `"abc".split(",")` and hundreds of other
  names and habits of C, C++, Go, JavaScript, Python, Rust and Zig get a
  note with the line to write instead. A name that is nearly right (`readFile`,
  `starts_wtih`, a field's `widht`) gets "did you mean `read_file`?", from
  the module, or the type's fields, variants and methods.
- **A variant that doesn't exist is always an error.** Where the other side
  was known while compiling, `builtin.target.os == .widnows` was false
  without a word, and so was a `switch` with such an arm and a guard such as
  `std.require(T.kind == .strukt)`. If a program stops compiling, that
  comparison was never true: the error names the variants there are.
- **`f"{x:.2}"` is told as what it is**: how a value is written comes after
  a `#`, `f"{x#.2}"`.
- **`[x].repeat(n)` takes up to 16 million items** (one million before), and
  says so beyond.
