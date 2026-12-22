- **Nox optimizes its own machine code.** `--backend native` with
  `-O safe`, `-O fast` or `-O small` now runs Nox's own optimizer
  (`compiler/opt.nox`): small procedures become part of their callers,
  locals live in registers, repeated work and checks that can't fail go
  away, and what nothing calls is left out. Programs built so run about as
  fast as through gcc at `-O3`, and build several times faster (the
  compiler itself in 6 s on four cores, where gcc needs 45). The
  optimized modes still go through C unless `--backend native` is given.
