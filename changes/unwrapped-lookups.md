- **A pointer into a container that has grown is an error however it was
  taken**, not only as `p := m&.get_ptr(k)?;`: with `orelse return`, `if
  m&.get_ptr(k)? => p:`, `for p: in list.elems`, by an assignment, from
  `list.elems[i]`, through a copy, an iterator or what `get_or_put`
  returned, and for a container in a field or behind a pointer
  (`this*.items`, a `*mut List(T)` parameter).
- **Growing a list or a map while a loop goes over it is an error**
  (`for x: in list.elems { try list mut&.append(a, x*); }`), unless the
  loop ends there.
- **Two correct uses are no longer refused**: a pointer that came out of a
  container by value (`p := nodes mut&.pop()?;` of a `List(*mut Node)`,
  then `nodes mut&.append(a, p)`), and one into a part of a struct that
  the method called doesn't change (`state.log(a, text)`, which only
  appends to its log).
