- **Long `else if` chains in kernels, and calls nested in calls, compile
  at once** (#287). Each `else if` of a kernel doubled the time to write its
  WGSL when a condition had to be worked out in steps before it (an item
  read with a check, a call): 14 of them took 19 s, and 24 never ended. They
  now take 0.02 s. In all programs, a call of a generic procedure doubled
  the time to check the calls among its arguments: `min(min(min(...)))`
  with 19 inside each other took 1.6 s, and now 0.05 s.
