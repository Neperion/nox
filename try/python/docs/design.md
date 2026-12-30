# Design

What this library learned from the others that join Python and a compiled
language, what it does differently, and what shows it. The runs below are from
December 2026: Python 3.13, NumPy 2.6, pybind11 3.1, Cython 3.3 and PyO3 0.30
(with rust-numpy), each with the same five functions. Every sentence about
this library has a test in `tests/`.

## A change to an array is never lost

A function that changes an array in place is called with an array of integers.
In pybind11, whose parameter is `py::array_t<double>`:

```
>>> a = numpy.array([1, 2, 3])
>>> pb.scale(a, 2.0)
>>> a
array([1, 2, 3])
```

It converted the array into a new one, scaled that, and threw it away. The
same happens with an array of `f32` and with a list. Its documentation says
how to turn that off (`py::arg().noconvert()`), for each parameter.

Here a parameter is the array's own memory or an exception:

```
TypeError: scale() 'xs': expected an array of f64, not of i64
```

Cython's memory views and rust-numpy refuse it too. So do slices, for items
that don't lie beside each other: a `View` takes those.

## Numbers fit or are refused

`add(1.5, 0)` with a C `int` gives 1 in Cython. Here a float is never an
integer, a number that doesn't fit is an `OverflowError` that names the
parameter and the type, and only `True` and `False` are a `bool`.

## One file for every Python

A module of pybind11 or Cython, and one of PyO3 unless it asks for the stable
interface (`abi3`), is for one version of Python: the files built for 3.13
didn't load in 3.12. They are built with Python's headers, and for Windows on
Windows.

This library reads no header and links nothing. It looks for Python's
functions by name in the Python that loads it, only those that are in all of
them. The one file of the tests loads in 3.9, 3.10, 3.11, 3.12, 3.13, 3.14 and
3.15, and in 3.13 and 3.14 without the lock, for which even `abi3` files need
another build. `nox build --target x86_64-windows` on Linux makes the file
that Windows' Python loads.

What it costs: a call goes through a table of addresses. A call with a number
is as fast as Cython's within 10 ns (README, "Speed"). Python's macros, which
reach into its objects, can't be used; the arrays and the calls don't need
them.

## Nothing is called that isn't written

In PyO3 and pybind11 an object's count goes up and down by itself, as copies
and scopes end. It is comfortable, and it hides two things: the calls
themselves, and the lock they need, so an object dropped on a thread without
the lock is a crash in an optimized build with pybind11, and waits in a queue
for a later call in PyO3.

Nox has no hidden calls, and this library adds none:

- An object from a call is yours, and `drop` and `keep` are written out.
- There are no operators on objects and no `for` over them: `call`, `item`,
  `iterate` and `next` are calls that can fail, and look it.
- The lock is taken and let go of by `lock` and `unlock`. In debug and safe
  builds, Python called without it stops the program and says so.

What it costs is a `defer o.drop()` below each object. Functions of a module
rarely have one: their parameters are plain values, or objects that Python
holds for the call.

## A result can't leak

A procedure that allocates its result and returns it would lose that memory,
as nobody frees it after Python's copy. In C++ and Rust the value frees
itself. Here the types that say "yours to free" (`*mut []T`, `*mut str`, an
array with a `drop`) don't compile as results, and the message says what to
write instead.

## The signature is Python's

pybind11 and PyO3 have names and defaults in a syntax of their own
(`py::arg("axis") = 0`, `#[pyo3(signature = (xs, axis=0))]`), next to the
documentation, where a second version for `help` may say something else. Here
one text is all of it: `"mean(xs, axis=0)"` names the parameters, gives the
defaults, and is what `help` and editors show. The compiler checks its number
of names against the procedure.

## A crash says where in Python it was

A failed check in Nox ends the program. In a module that would leave a Python
user with a line of a language they may not know. So a panic first writes what
Python had printed and the lines of Python that led there. PyO3 turns a panic
into an exception instead, by unwinding the stack, which Nox doesn't have: a
program goes on there with whatever the panic left half done.

## Starting Python finds your Python

Embedding guides link one version of Python when the program is built, and
then `sys.path`, virtual environments and `sys.executable` are wrong in ways
that depend on the system. `start` asks the `python3` that you would run for
its library, its folders and its path, opens that library and sets the same
ones. It was tried with conda's 3.9 to 3.15, a virtual environment, and
Windows' own Python 3.13.

## Left out, on purpose

- **Converting lists into arrays**: `numpy.array(xs)` in Python is one call,
  and seen.
- **A syntax tree or macros**: a module is a list of ordinary calls.
- **`Py_Initialize` twice**: NumPy and many others crash or refuse a second
  start, so `stop` is the end.
