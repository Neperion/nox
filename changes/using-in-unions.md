- **`windows.h` can be imported.** A field of a `union.raw` can have
  `using`, as a struct's: its members are the union's too. C headers with
  an unnamed struct inside a union need it, and importing one failed with
  `unexpected keyword 'using'`. `import("windows.h").LARGE_INTEGER` now has
  `li.LowPart` and `li.QuadPart`, as in C. The standard library's own
  declarations of Windows functions agree with the header's, so a program
  can use both.
- **An unknown field of a `union.raw` is named in the error**, read or in a
  literal: it was `not supported yet`.
