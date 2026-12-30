- **A malformed chunk size no longer stops a program that reads an HTTP
  body.** `http.BodyReader` (and so `http.Client`) panicked when a chunk's
  size wasn't a number, so any peer could end the program; it is now the
  error a malformed body always was. Sizes and `Content-Length` are digits
  only: `1_0` and `+5`, which `parse` takes, are refused.
- **`http.resolve_url(a, base, link)`: where a relative link leads** (RFC
  3986). `Client.fetch` uses it for redirects, and now follows `../page` and
  `?page=2` to the right place.
