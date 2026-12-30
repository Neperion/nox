- **A struct, tuple or array of `Vec`s stays in registers** in optimized
  builds with Nox's own code generator, also when loops fill it and
  procedures take and return it. It was copied through memory in pieces of 8
  bytes. A Fourier transform's loop over pairs of `Vec`s takes 510 ns for
  every processor, 345 with AVX2 and 275 with AVX-512, where it took 1,600,
  1,720 and 2,270: as fast as with each `Vec` in a variable of its own.
- **`any` and `all` of a mask that a `splat` of a run-time value went into**
  (`(a == b or M.splat(on)).any()`) could give the wrong answer or stop the
  compiler in optimized builds.
