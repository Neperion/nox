- **Loops of `-O safe` programs have fewer checks.** The optimizer now sees
  what a loop's variable stays within when it goes up or down by more than
  one, in several places or in loops inside: `while n - i >= 8 { ...
  bytes[i..i + 8] ...; i += 8; }` checks nothing any more, and neither does
  the `bytes[start..i]` of a loop that looks for the end of a word.
- **Searching text is 4 to 9 times faster**: `index_of`,
  `index_of_scalar`, `last_index_of_scalar`, `contains`, and with it `split`
  and `tokenize` (twice as fast). `order` and `reverse` of bytes are 4 times
  as fast, `std.ascii.eq_ignore_case` 8 times.
- **Checking and counting UTF-8 is 3 to 10 times faster**
  (`std.unicode.utf8_validate`, `utf8_valid_up_to`, `utf8_count`),
  `std.base64`'s `decode` 12 times, CRC-32 5 times and Adler-32 twice.
- **An `u128` or `i128` that a loop counts up by one was wrong in optimized
  builds** once its lower 64 bits started from 0 again, if those were asked
  for: `u64.truncate(i) < 100` stayed false.
- **Reading long decimal numbers is 3 to 4 times faster**: `f64.parse` and
  `f32.parse` of 17 to 19 digits, as `print` and JSON write them, multiply
  with a power of five of 128 bits now, and only numbers right beside the
  middle of two floats still take the slow way.
- **Unpacking DEFLATE data (zlib, gzip, PNG, ZIP) is twice as fast**, and
  asks its input for nothing past the end of the data: a connection that
  stays open doesn't keep it waiting any more.
- **A `Reader.fixed` asked for more bytes than its whole slice says
  `.end_of_stream`** as it does for fewer, not `.too_long`; so does
  `decompress` of nothing (`.truncated`).
- **JSON strings are read 8 bytes at a time**: long texts 4 times faster.
