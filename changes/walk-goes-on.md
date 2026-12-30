- **A walk through folders goes on past one it can't open.** After an error,
  `w mut&.next(s)` of `fs.walk` carries on after that folder, and
  `w&.current()` says which it was. It did go on after a folder that couldn't
  be opened, but nothing said so or which folder it was, and one whose
  listing broke off gave the same error for ever.
