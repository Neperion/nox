- **`std.unicode.line_breaks(text)` walks the places where a line of text
  may be broken.** By the rules of Unicode's UAX #14: after spaces and
  hyphens, between Chinese and Japanese characters, never before a comma
  or inside a number. Each place says whether the line must end there. It
  allocates nothing, and passes all 19,346 of Unicode's test cases.
