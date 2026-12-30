- **A tar archive that ends right after its last file is read.**
  `std.archive.tar` and `archive.unpack` stopped the program (`-O safe`) or
  read past the archive when the zeros that fill the last file's block were
  missing.
