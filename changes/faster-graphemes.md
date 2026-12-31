- **`std.unicode` finds the ends of characters 2 to 3 times faster** in
  text that isn't plain English (`graphemes`, `grapheme_end`, `width`,
  `text_width`): a line of 42 Arabic characters is cut in 0.8 µs instead
  of 2, and one of 26 Chinese and Japanese ones in 0.45 µs instead of 1.5.
