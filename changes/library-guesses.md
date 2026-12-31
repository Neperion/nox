- **A library says what the compiler answers to a name it doesn't have.**
  (#NNN) `guesses.nox`, beside its `build.nox`, lists the words that people
  bring from elsewhere, with a note for each: `win mut&.swapBuffers()` is
  still an error, and it says "a picture is shown by
  `win mut&.present(pixels, width, height)`". std's own list worked that way
  already. `tools/library.nox` has a new check, `guesses`, that each word is
  answered and that the names in the notes are there.
- **A method without its call is told so.** (#NNN) `x.finish` said that `x`
  has no field `finish`; now it adds "`finish` is a method, which has to be
  called: `.finish(...)`". Through a pointer, `p.finish` asked for
  `p*.finish`, which has none either.
