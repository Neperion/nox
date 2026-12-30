# python

Python and [Nox](https://github.com/Neperion/nox), each from the other:

- **A Python module written in Nox.** Ordinary procedures become functions
  with names, defaults, documentation and Python's exceptions. NumPy's arrays
  come in without a copy.
- **A Nox program that runs Python** and any of its packages.

Building needs nothing of Python: no headers, no library, no build system. One
file works with every Python from 3.9 on, and is built for another system as
any Nox program is.

```nox
std := import("std.nox");
python := import("python");

mean := proc(xs: *[]f64) -> std.Result(python.Error, f64) {
    if xs.len == 0 { return python.raise(.value_error, "the array is empty") }
    total := 0.0;
    for x: in xs { total += x* }
    return total / f64.from(xs.len);
};

extern PyInit_stats := proc() -> ?python.Object {
    return python.module("stats", "Statistics.", [
        python.function("mean(xs)", "The mean of an array.", mean),
    ]&);
};
```

```sh
nox build stats.nox --shared -O fast -o stats.so
python3 -c "import numpy, stats; print(stats.mean(numpy.arange(5.0)))"      # 2.0
```

## Getting started

You need [Nox](https://github.com/Neperion/nox) (its README says how to
install it or build it from source). Add this library to your project's
`build.nox`, with the commit you want:

```sh
nox fetch --save python https://github.com/Neperion/python/archive/COMMIT.tar.gz
```

Then `import("python")`. The examples run from a checkout:

```sh
nox run examples/report.nox                                          # Nox runs Python
nox build examples/stats.nox --shared -O fast -o examples/stats.so   # Python uses Nox (needs NumPy)
python3 examples/stats.py
```

On Windows the module's file is `stats.pyd`. From any system: `nox build
stats.nox --shared --target x86_64-windows -o stats.pyd`.

## A module for Python

`python.function(signature, documentation, procedure)` makes a function. The
signature is written as in Python and names the procedure's parameters in
order:

```nox
python.function("scale(xs, factor=2.0, *, way='fast')", "...", scale)
```

Defaults are Python expressions, worked out once when the module is imported.
`*` and `/` mean what they do in Python. A signature with more or fewer names
than the procedure has parameters doesn't compile.

`python.module` gives the module as an object, so a constant is one line:
`made.set("VERSION", "1.2"&)`.

### What becomes what

| Nox | from Python | to Python |
|---|---|---|
| `i8` to `i64`, `u8` to `u64` | an integer that fits, else `OverflowError` | an integer |
| `f16`, `f32`, `f64` | a number | a float |
| `bool` | `True` or `False` (NumPy's too), nothing else | the same |
| `*str`, `f"..."` | text (it stays Python's, for the call) | text |
| `*[]u8` | `bytes`, `bytearray`, any memory of bytes | `bytes` |
| `*[]T`, `*mut []T` | the memory of an array of just that type | a list |
| `python.View(T, N)`, `MutView` | an array of `N` dimensions, in any order | a NumPy array |
| `sci.Array(T, N)` | the same | a NumPy array |
| `python.NumpyArray(T)` | | the array itself |
| `?T` | `None` is null | `None` |
| a tuple | a tuple or list of that many | a tuple |
| a struct | a dict, or an object with those attributes; a field's default counts | a dict |
| a union without payloads | the name of a variant, as text | the name |
| `python.Object` | anything (it stays Python's, for the call) | the object |
| `()` | | `None` |

What doesn't fit is an exception that names the function and the parameter:

```
>>> stats.mean(numpy.arange(3))
TypeError: mean() 'xs': expected an array of f64, not of i64
```

Nothing is converted behind your back. A list isn't copied into an array, and
an array of `f32` isn't copied into one of `f64`: what a function wrote into
such a copy would be lost.

A type of your own takes part with `T.from_python: proc(o: python.Object) ->
Result(python.Error, T)` and `T.to_python: proc(v: T) -> Result(python.Error,
python.Object)`.

### Arrays

A slice is an array of one dimension whose items lie beside each other. A
`View` is any other: `m.at([row, column])`, `m.shape`, and `m.run()` for all
items as a slice when they do lie so. `MutView` also has `m.set([row, column],
x)`.

A new array is NumPy's own, written in place:

```nox
out := try python.NumpyArray(f64).new([rows, columns]&);
for x: in out.items { x* = 0.0 }                // row by row
return out;
```

A matrix of [sci](https://github.com/Neperion/sci) is a parameter as it is:
`proc(m: sci.Matrix(f64)) -> f64`.

### What a function gives

A result is copied for Python. Memory that the procedure allocated would be
lost then, so a result of type `*mut []T`, `*mut str` or `sci.Array` doesn't
compile. Make the object, then free:

```nox
text := try join(a, words);
defer a.free(text);
return python.from(text);
```

### Exceptions

`return python.raise(.value_error, f"{n} is too many")` raises. So does any
other error a procedure returns: as `RuntimeError`, with the words of its
`describe`. An exception that Python code raised in a call from Nox goes on as
it was.

A panic (an index out of bounds, an overflow in a debug or safe build) ends
the whole program, as it does in Nox. It first writes what Python had printed
and the lines of Python that led there:

```
Python, most recent call last:
  File "job.py", line 12, in clean
    stats.fold(xs)
panic: index out of bounds: index 7, length 7
    at stats.nox:31:9
```

### Python's lock

Python runs on one thread at a time, the one that holds its lock. A function
that works for long on its own can let the others run:

- `python.unlocked_function(...)` in place of `function` runs all of it
  without the lock. A procedure with Python's objects in its parameters or its
  result doesn't compile there.
- `free := python.unlock(); defer free.lock();` does it for a part.

`try python.check_interrupt()` now and then lets Ctrl+C end a long function.
On a Python without the lock (3.13t and later), a module that is safe on
several threads at once says so: `python.module(name, doc, functions, .{
.free_threaded = true })`.

## A program that runs Python

```nox
try python.start();                                    // the `python3` of this computer, with its packages
numpy := try python.load("numpy");
defer numpy.drop();
xs := try numpy.call(python.Object, "linspace", (0.0, 1.0, 5));
defer xs.drop();
mean := try xs.call(f64, "mean", ());                  // the result as the type you name
rows := try xs.call_named(python.Object, "reshape", (5, 1), .{ .order = "F"& });
```

- `call(R, "name", args)` calls a method, `get(R, "name")` reads an attribute,
  `item(R, key)` an item, `apply(R, args)` calls the object itself. `R` is
  what you want: `f64`, a struct, `()`, or `python.Object` for the object.
- `python.run(lines)` runs Python code, `python.eval(R, expression)` gives its
  value.
- `iterate` and `next` go through what a `for` in Python would: `while (try
  it.next(f64))? => x: { ... }`.
- `python.borrow(*mut []f64, xs)` lends an array's memory.
- An exception is the error `.raised`. `e.describe()` has its text,
  `python.print_error()` prints it with Python's traceback.
- Other threads of the program take the lock first: `held := python.lock();
  defer held.unlock();`.

**Every object that a call gives is yours to `drop`.** Nothing is retained or
released behind you: `o.keep()` and `o.drop()` are Python's `INCREF` and
`DECREF`.

Python is found when the program starts: `python3` on the `PATH`, in its
virtual environment if one is active, or the one you name: `python.start(.{
.program = "venv/bin/python"& })`. It needs Python's shared library, which
Debian and Ubuntu have in `libpython3-dev` and conda in `libpython`.

## Speed

A call with its arguments, in nanoseconds (Python 3.13, one core of a cloud
machine; the empty Python function that makes the call is in it, 15 ns):

| | this library | pybind11 3 | Cython 3 | PyO3 |
|---|---|---|---|---|
| `half(3.0)` | 35 | 54 | 32 | 46 |
| `add(1, b=2)` | 58 | 104 | 38 | 59 |
| `greet("you")` | 58 | 92 | 42 | 83 |
| the sum of a NumPy array of 10 | 69 | 238 | 137 | 114 |
| size of the module (five functions) | 49 KB | 257 KB | 231 KB | 670 KB |

## Limits

- No Python classes made of Nox structs yet: a struct goes as a dict.
- Up to 12 parameters. Integers up to 64 bits.
- Arrays of numbers only: no arrays of structs, text or complex numbers.
- No wheels: `nox build` makes the module's file, and packing it is up to you.
- CPython only (PyPy is untried), and one Python in a program: `stop` ends it
  for good, since NumPy and others can't be loaded a second time.
- Tried on Linux x86-64 with 3.9 to 3.15, with and without the lock, and on
  Windows' Python 3.13 in Wine, without NumPy. macOS and ARM build, and
  haven't run yet.

[docs/design.md](docs/design.md) says why it is as it is, and what it does
differently from pybind11, PyO3, Cython and ctypes.

## License

[MIT](LICENSE)
