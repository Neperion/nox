- **Release builds no longer lose part of a union's value.** A union keeps
  a small payload in the padding of its largest one when it can, and gcc
  before 15.2 could drop some of those bytes when it optimized (its bug
  117423), so that a program built with `-O safe`, `fast` or `small`
  read another value there, or crashed. The C code now names that padding.
  A union whose largest payload is a `struct.ordered` no longer uses its
  padding, and can be a few bytes larger.
