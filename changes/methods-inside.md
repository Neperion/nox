- **A method attached inside a procedure to a type from outside it is an
  error.** `Point.twice := proc(..)` in a body was there only for what the
  compiler checked after that body, so the same program compiled or not
  depending on the order of two imports. Attach it at the top level of a file.
  A type the procedure declares itself takes methods there as before.
