- **A number too large for an `i32` in a variable without a type is right
  in programs made through C.** `base := 1_000_000_000_000;` takes the type
  its uses give it, `i64` in `k - base` with `k: i64`. The variable was an
  `i64`, but with `--backend c` (which `-O small`, WebAssembly and most
  other targets use) the number was cut to an `i32` on its way there, and
  the program went on with `-727379968`.
