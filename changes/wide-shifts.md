- **A wrong result in optimized AArch64 builds is fixed.** A loop that ran
  on vectors, shifted numbers of 32 or 64 bits by 16 bits or more and kept
  only their low 8 or 16 bits could get wrong ones (`-O safe` and
  `-O fast`).
