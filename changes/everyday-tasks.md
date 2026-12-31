- **A hundred everyday tasks, ready to copy.** `docs/learn/everyday.md`
  shows how programs do what they do all day: cut a text apart, count
  words, copy a folder, read JSON, answer a web request. The test suite
  runs every one. What was missing for them is in `std` now:
  - `std.hex`: bytes as hexadecimal digits and back.
  - `text.split_once("="&)`: what is before the first `=` and after it.
  - `fs.append_file(s, path, bytes)`.
  - `Color.from_tag_name("red"&)`: a union's variant from its name.
  - `try` takes every error of the library in a procedure that returns
    `Result(Error)`: those of `std.cli`, `std.archive`, signatures,
    decryption and `http.parse_request` were refused.
  - `fetch`, `open`, `process.run`, `archive.unpack` and `jobs.Pool.start`
    need no `.{ }` when you have no options to give.
- **Breaking: `archive.Error` says what is wrong with an archive in one
  variant.** `.corrupt` is `.{ .archive = .corrupt }` now (`truncated`,
  `unsupported`, `checksum` and `unsafe_path` too), which is how
  `std.Error` holds it.
