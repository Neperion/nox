- **std does more of its work many bytes at once.** Nothing changes in a
  program. On a cloud Xeon with AVX-512, for 1 MB: checking or counting
  UTF-8 with accents and Japanese goes from 0.5 to 6 GB/s (what `str`,
  `json` and `unicode` do with text from outside; 200 bytes in 36 ns, not
  190), base64 from 2.1 to 6 GB/s and back from 2.5 to 6,
  `hex` from 2 to 6.5 GB/s and back from 0.7 to 3.8,
  `ascii.index_of_ignore_case` from 0.7 to 13 GB/s, and random bytes from 3
  to 8 GB/s, the same ones as before for a seed. `items.has(x)`,
  `index_of_scalar` and `last_index_of_scalar` look at 64 bytes of numbers at
  once, whatever their size: 5 to 9 times faster in long slices, a sixth
  faster for numbers of 8 bytes. UTF-8 and base64 take
  AVX2 or AVX-512 where the processor that the program runs on has them.
- **CRC-32 with the processor's instructions for it**, on x86-64 and AArch64:
  25 GB/s instead of 2 (gzip, ZIP and PNG; `std.compress.Crc32`). Nox's own
  assembler knows AArch64's `crc32b` to `crc32cx`.
- **`fs.copy_file` lets Linux and macOS copy.** Where the file system can, both
  files share their bytes until one is changed: 256 MB take 11 microseconds,
  not 96 to 161 milliseconds, on Btrfs and XFS. On macOS so does a new file,
  on its own file system, APFS. Elsewhere on Linux the bytes no longer go
  through the program: a quarter faster on ext4.
- **`v.shuffle(...)` takes places that are worked out.** Any array known at
  compile time will do, also what a procedure gives for it, so a generic
  procedure can shuffle a `Vec` of any width: `v.shuffle(from_last(N))`. A
  `Vec` read from memory of which a shuffle takes only some items is no
  longer read item by item, and one that is shuffled once and used several
  times is put together with as few instructions as if used once.
- **Several questions about the same `Vec` take fewer instructions**, such as
  `((a == 0xE0 and b < 0xA0) or (a > 0xF4)).any()`: one question at the end,
  with `x >= n` as cheap as `x > n`, and AVX2 and AVX-512 use what is in
  memory without loading it first.
- **`Vec`s of `i64` and `u64` are compared at once on every x86-64
  processor**, not only with AVX2, and loops that ask whether such numbers are
  equal take two at a time: counting them in a slice goes from 0.41 to 0.26
  nanoseconds each.
