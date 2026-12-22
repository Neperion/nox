- **Procedures that call themselves last are loops in optimized builds.** A
  procedure whose last step is `return f(...)` with itself as `f` goes back
  to its start (a sorting procedure for its second half, say), and with
  `-O fast` so does `return x * f(n - 1)` or `return 1 + f(next)` if that is
  its only way of calling itself: such procedures take about 40% less time,
  and no stack.
