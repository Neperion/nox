- **`-O safe` and `-O fast` builds for AArch64 Linux and macOS are Nox's
  own optimizer's**, as those for x86-64 are. They are built four times
  faster and more: the compiler in 5 s instead of 97. With `-O fast`,
  programs run between 15% fewer and 16% more instructions than through
  gcc; with `-O safe` often fewer, but up to three times as many where a
  procedure calls itself over and over. `--backend c` builds through the C
  compiler as before, and so does a build with `--cpu` or a `--cflag` for
  its optimizer.
