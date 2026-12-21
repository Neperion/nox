- **The code of f-strings is reused after an edit.** Each f-string is
  written by a small procedure of its own, 2,400 of them in the
  compiler, and a native build that follows an edit made them all
  again. They are now kept in the cache like the rest, in 16 groups,
  and only a group with an f-string that changed is made again.
  NUMBERS_PLACEHOLDER
