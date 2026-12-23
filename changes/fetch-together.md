- **Two builds can fetch the same package at the same time**: each now
  unpacks it into a folder of its own, and the first to finish puts it into
  the cache. They shared one folder before, so all but one could stop with
  "cannot move ... directory not empty", and the package kept in the cache
  could lack files. If a package seems to lack files, delete `p` in the
  compiler's cache folder: the next build fetches it again.
