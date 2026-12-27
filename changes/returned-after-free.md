- **Returning memory that a `defer` frees is an error**:
  `defer list mut&.drop(a);` then `return list.elems;` compiled, and gave
  the caller a pointer to freed memory, because the value is made before
  the `defer` runs. So is using a copy of a pointer after its memory was
  freed (`s := list.elems; list mut&.drop(a); s[0]*`,
  `q := p; a.destroy(p); q*`). To hand the memory over, free it only on
  failure (`@failure defer list mut&.drop(a);`, then `break @failure;`
  before the `return`), or return a copy (`a.dupe(...)`).
- **`std.heap.allocator` fills freed memory with `0xAA`** in `debug` and
  `safe` builds (the first 4 KiB of a large block), so a stale pointer the
  compiler can't see reads obvious garbage, not a plausible `0`.
- **An edit no longer hides a use after free from the next build**: when
  only the body of a procedure in another file changed to free its
  parameter, or to return another one, `nox build` and `nox check` said
  its callers were fine until the cache was emptied.
