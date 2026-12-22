- **`-O fast` builds for x86-64 Linux and Windows are Nox's own optimizer's**,
  as `-O safe` ones are. They are built at least seven times faster and need
  no C compiler (a program that uses no C), and run as fast as before on
  average; procedures that call themselves can take twice as long.
  `--backend c` builds through the C compiler as before, and so does a build
  with `--cpu` or a `--cflag` for its optimizer.
- **Loops run up to 20 times faster in `-O safe` and `-O fast` programs for
  x86-64.** Nox's own optimizer does several turns at once of loops that add
  up an array or look for its largest number, that choose between two
  values, or that read bytes and write wider numbers (or the other way
  round), and turns loops of a few turns, always as many, into those turns.
  A 4x4 matrix product takes 5 times less time than before, a sum 4, a
  picture blurred 20 (3.4 with `-O safe`, a third less than through gcc).
