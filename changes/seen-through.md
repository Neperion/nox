- **A parameter `m: Matrix(T)` takes every `Array(f64, 2)`.** Where a type
  function only gives a type that others make too (`Matrix := proc(T: type) ->
  type { return Array(T, 2) };`), a call or a method matched only if some code
  checked before had written `Matrix(f64)`. So a correct program could be
  refused with "no matching instance", and after an edit `nox check` and the
  editor could report that until the cache was deleted. `T` is now told from
  the type alone.
