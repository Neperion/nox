- **`nox test --fuzz` builds 25 times faster.** The program tells in Nox's
  own machine code which ways it went and what it compared: no C compiler is
  needed, and after an edit only what it changed is built again. A test of
  the JSON reader takes 0.18 s to build instead of 4.7, and 0.03 s instead of
  4.5 after an edit. The search tries 2 to 3 times as many inputs a second.
- **`nox test --fuzz` finds more.** Where an input has one of two numbers or
  texts that the program compared, the other one is tried in its place:
  written from either end or in digits, and one more or less. That is
  how it gets past a magic number, a length or a keyword. With C files on
  the command line, too, where the C compiler has the program tell.
