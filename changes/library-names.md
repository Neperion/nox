- **An error in a procedure that nothing uses is always shown.** It wasn't
  when the library has something of the same name in a branch left out for
  the program (`item := proc() { x: u32 = "a"&; };` in a program that
  fills a `HashMap`): `nox check` said `ok`, with a warning that the
  procedure isn't used.
