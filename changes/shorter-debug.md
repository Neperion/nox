- **Debug builds of x86-64 have less code and run faster.** Temporary
  values share their places on the stack, numbers are worked out in the
  registers they are in, and a procedure has one end that every `return`
  goes to. The compiler built in debug mode has 20.9 MB of code instead
  of 27.1 MB, and checks its own source 10% faster.
