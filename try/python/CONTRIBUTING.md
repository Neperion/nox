# Contributing

Bug reports and questions go in the
[issues](https://github.com/Neperion/python/issues). For a bug, say which Nox
(`nox version`), which Python (`python3 -VV`) and which system, and add the
smallest module or program that shows it.

For a change:

1. `nox run tests/run.nox` passes. Name other Pythons to run them too: `nox
   run tests/run.nox -- python3.9 python3.14t`. The tests that need NumPy are
   left out without it.
2. A fix comes with a test that fails without it: in `tests/module_test.py`
   for what Python calls, in `tests/host_test.nox` for what Nox calls.
3. `nox fmt .` formats the files, and `nox check python.nox` gives no warning.
   Nox's [checks for
   libraries](https://github.com/Neperion/nox/blob/main/docs/reference/libraries.md)
   run on every change.
4. The changelog has a line for what users notice.

## How it is laid out

- `python.nox`: what the library gives. The rest is in `inner/`, which can
  change at any time.
- `inner/api.nox`: Python's C functions, found by name when the program runs.
  Only those of its [stable
  interface](https://docs.python.org/3/c-api/stable.html) and what every
  CPython from 3.9 on has.
- `inner/values.nox`: objects, exceptions, and values both ways.
- `inner/arrays.nox`: views, lent memory, NumPy's arrays.
- `inner/functions.nox`: signatures and modules.
- `inner/host.nox` and `ask.py`: starting Python, its lock.

Two rules hold for every change: nothing is retained, released or converted
without a call that the reader sees, and a call with anything at all in it
ends in a result or an exception, never in a crash.
