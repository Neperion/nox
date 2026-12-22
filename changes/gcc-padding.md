- **Release builds no longer lose part of a union's value.** A union keeps
  a small payload in the padding of its largest one when it can, and gcc
  before 15.2 could drop some of those bytes when it optimized (its bug
  117423), so that a program built with `-O safe`, `fast` or `small`
  read another value there, or crashed. The C code now names that padding.
  A union whose largest payload is a `struct.ordered` no longer uses its
  padding, and can be a few bytes larger.
- **Release builds for Windows keep thread-local data right with gcc 16.**
  A write to a `static.thread` array or struct could go to the program's
  first copy of it instead of the thread's, in a program compiled as
  several C files: gcc 16 mixes the two up when it optimizes. The gpu
  library then reported an empty error for every shader. The C code now
  takes the variable's address in a way that gcc gets right.
