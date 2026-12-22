- **Nox optimizes its own machine code.** `--backend native` with
  `-O safe`, `-O fast` or `-O small` now runs Nox's own optimizer
  (`compiler/opt.nox`): small procedures become part of their callers,
  locals live in registers, repeated work and checks that can't fail go
  away, and what nothing calls is left out. Programs built so run about as
  fast as through gcc at `-O3`, and build seven to ten times faster (the
  compiler itself in 7 s on four cores). The optimized modes still go
  through C unless `--backend native` is given.
- **An `f80` keeps its value in more places.** `f64.from(x)` and other
  conversions of an `f80` made in the same procedure gave a wrong number in
  debug builds for AArch64, and `u80.bitcast(x)` could have bits above its
  80 on x86-64. Both are right now.
