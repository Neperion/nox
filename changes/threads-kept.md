- **Threads kept in a list may be joined from there.** A thread that uses a
  local's address was refused as "never joined" unless the same name was
  joined: not after `all mut&.append(a, t)`, `[t, u]`, `pair.first = t`,
  `wait_for(t)` or `u := t`. A thread that is stored or given to a procedure
  counts as kept now. One that is dropped, detached, or only returned is
  still an error.
