- **A mistake of the compiler doesn't stop every build after it.** When the
  compiler itself panics or crashes, it now says that this is its own mistake
  and where to report it, and the next build of that program starts from
  nothing: what was kept of earlier builds may have led to it, and would have
  again until the cache was deleted.
