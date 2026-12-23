- **Copying and comparing a few bytes takes no call in optimized
  builds.** `out[0..8] = x`, `std.mem.from_bytes`, `text.eq("return"&)`
  and clearing a small array are the one or two instructions the
  processor has for them where the size is known, and slices of whole
  numbers are compared with C's `memcmp` elsewhere. Reading the fields of
  a header takes 40% less time than before, less than with gcc, and
  looking a word up among a dozen others 40% less, about as long as with
  gcc. The compiler itself, which does a lot of that, runs 7% fewer
  instructions. Nox's own optimizer does it, with `-O safe`, `-O fast`
  and `-O small`.
