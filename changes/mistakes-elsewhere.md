- **A program that never was without a mistake is checked as fast as another
  after an edit.** A mistake of syntax, a constant of the wrong type, or C
  functions that don't fit the system's headers (a port to another system) had
  everything checked again each time, as long as there hadn't been a check
  without any. With a mistake of syntax in it from the start, the compiler's
  own check after an edit takes 0.06 seconds instead of 0.6.
- **A mistake in a procedure that only generic procedures call** no longer has
  everything checked again: in programs that use `ui` or `media` 0.03 to 0.05
  seconds instead of 0.2 to 0.4.
