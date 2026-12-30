- **A redirect to another site no longer takes your password along.**
  `http.Client.fetch` sent the caller's `Authorization` and `Cookie` headers
  to wherever a server redirected it. They now stay with the scheme, host and
  port of the URL they were given for (and its step from http to https).
- **`http.Client` refuses a header that would start another line.** A name
  that isn't a word, or a value with a line break, is the new
  `HttpError.bad_header`: a value that came from outside could add headers, or
  a whole second request.
- **`http.resolve_url` no longer panics when the base has no `//`**
  (`mailto:me@a`, `urn:x/y`), and resolves links against it as RFC 3986 says.
- **Unpacking has a limit.** A few kilobytes can hold gigabytes, so
  `decompress` of `std.compress.flate`, `zlib` and `gzip` stops at 1 GiB, and
  `archive.unpack` at 4 GiB of files, with the new error `too_large`; both take
  another limit as `.{ .max_size = N }`. A ZIP member is unpacked no further
  than the size it says it has.
- **`archive.unpack` frees all it allocates**, and the time that an archive's
  links take no longer grows with the square of their number.
- **`std.testing.run_out_of_memory(work)`** runs a procedure with memory that
  fails at its first allocation, then at its second, and so on until there is
  enough, and checks that it says so each time and leaves nothing behind. In
  std it found an `io.Allocating` that said "the buffer is full" and a
  `time.Zone` that said "not time zone data" when memory ran out.
