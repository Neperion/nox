- **`if f*(x)? => name:` compiles.** Naming what a call through a pointer
  gives, in the condition of an `if` or a `while`, was an error that said a
  binding is only valid there.
- **A local procedure has an address whatever others are named.** `f&` was
  an error when a local procedure of the same name, in another procedure of
  the program, uses the variables around it.
