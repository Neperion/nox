- **Every use after a `drop` in the same procedure is an error**, not only
  a plain read of the variable: a second `drop`, `list mut&.append(a, 1)`
  (a call whose body reads the list before it writes it), a field or what
  a pointer leads to (`this*.list mut&.drop(a);`, then `this*.list`), what
  the `defer` of an inner block dropped, and the next turn of a loop. It
  found a use after free in `std.http`: `Client.fetch` returned the body
  it had just freed when an HTTPS server closed the connection without
  saying so.
- **`drop` in `std` always ends with `this* = undefined;`** where it frees
  memory (`HashSet`, `Fetched`, `tls.Connection`, `tls.Identity`,
  `crypto.Bundle`, `ArchiveFile`, `term.Parser` and the regex matches
  didn't), so using one afterwards is an error too.
