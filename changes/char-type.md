- **`char`, a type for characters.** One Unicode code point in 4 bytes,
  as Rust's: never a surrogate nor above 10FFFF, so a `?char` takes 4 bytes
  too. `x := 'a'` is a `char`, `text.chars()` gives them, `f"{c}"` prints the
  character, and they compare, `switch` and serve as keys of a `HashMap`. A
  literal still takes the type its place asks for (`text[0]* == 'a'` and
  `b - '0'` are about bytes). A `char` isn't a number: `u32.from(c)` is its
  number, `char.from(n)` the character with one (`char.new(n)`: null when
  there is none), `c.digit_value(10)` a digit's value.
  - To update: `x := 'a'` was an `i32`; give it a type where a number is
    meant (`x: u8 = 'a'`). A type or variable of yours named `char` needs
    another name (or `@"char"`), and a `switch` on every `T.kind` a `.char`.
- **`std.unicode`, `String` and `std.term` take and give `char`s** instead
  of `u32`s: `utf8_encode(c, out)` and `utf8_len(c)` can't fail any more (no
  `try`), `utf8_decode` gives a `Decoded` with `char` in place of
  `code_point`, `s.pop()` a `?char`, a key pressed is `.{ .char = 'q' }`.
  `std.json` reads and writes a `char` as a string of one character, and
  `std.cli` takes an option of one, `std.csv` a field. `c.ascii()` is the byte of an ASCII
  character, for the procedures of `std.ascii`.
- **A top-level constant can be a character** (`SEPARATOR := ',';`), which
  was "not supported yet".
