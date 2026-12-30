- **A `require` that fails always says why.** Written `std.require(...)`, or
  inside an `if`, a loop or `main`, it said "not supported yet" instead of
  its message. It may also use what the body declared before it, and a
  procedure of your own named `require` isn't taken for the builtin one.
