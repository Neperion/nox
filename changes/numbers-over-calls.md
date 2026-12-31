- **A call's result is right beside many numbers in vector registers.** In
  optimized builds for x86-64, a procedure that kept whole numbers of 8 bytes
  in vector registers over a call (the parts of a tuple of floats, say) could
  then read one of them in place of the call's result, and take the wrong way
  of an `if`. They come back without going through the result's register now.
