- **`-O fast` through C no longer takes minutes for some large programs.**
  Each of the C files that a build with `--backend c` compiles side by
  side has copies of the small procedures it calls; in a program of many
  small ones, one file had a copy of them all, and the other cores waited
  for it. A generated program of 350,000 lines builds in 24 s instead of
  83 s.
