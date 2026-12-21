- **`return try f();` makes the call through the C backend.** Where `f`
  returns a `Result` without a value and the caller one with another error
  type, a build through C (`-O fast`, `-O small`, `--backend c`) left the
  call out: `f` never ran, and the caller returned `.ok`. Native debug
  builds were right.
- **A part of a part of an array** (`data[i..][..4]` with an `i` known only
  when the program runs) works through the C backend; it was "not supported
  yet" there.
