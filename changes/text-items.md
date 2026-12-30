- **An array of bytes written as text gives its items at compile time.**
  With `DIGITS: [16]u8 = "0123456789abcdef";`, a constant worked out by a
  procedure that reads `DIGITS[i]` held the low byte of an address instead
  of the character, and through C the build stopped. Changing an item of
  such an array while compiling, and `for c: in DIGITS`, were errors.
