- **A pointer into a container that has grown is an error in an optional or
  a union too**: `p := cache?&.get_ptr(k)?; try cache? mut&.put(a, k2, v);`
  and then `p*`, and `for x: in cache?.elems { ... }` around a call that
  makes it grow.
