# Playground

A place to toy with Nox. Nothing here is part of the compiler or the
documentation proper: it's a scratch area with a few programs to start
from and a loop that reruns your program every time you save it.

## The loop

```
python playground/play.py                       watch playground/scratch/main.nox (made for you)
python playground/play.py --new idea            start playground/scratch/idea.nox
python playground/play.py --new s --from shapes start from a starter instead
python playground/play.py FILE                  watch any file
python playground/play.py FILE --test           run its test... procedures
python playground/play.py FILE --c              show the C it compiles to
python playground/play.py FILE -- -O fast       pass options on to nox
```

Each save of the file (or of a `.nox` file next to it, or of the standard
library) clears the terminal and runs it again. `playground/scratch/` is
ignored by git: it's yours to fill with half-finished ideas. Move what you
want to keep somewhere else.

The loop is a Python script, for now. Without it, `bin/nox run FILE` does
a single run.

## Starters

Each starter runs as is and begins with a few **Try:** suggestions, small
changes that show one thing about the language: a compile error with a
good explanation, a runtime check firing, a type computed by the compiler.
They are run by the test suite, so they always work.

| Starter | Shows |
|---|---|
| `fizzbuzz` | loops, ranges, format specs, overflow checks |
| `shapes` | tagged unions, exhaustive `switch`, methods |
| `generics` | generic procedures, `require` guards, types built at compile time |
| `memory` | allocators passed explicitly, `defer`, `DebugAllocator` leak reports |
| `comptime` | procedures run by the compiler, `builtin.target` and build modes |
| `breakme` | runtime safety: uncomment one `// BREAK` line at a time |
| `guess` | reading what the user types (`io.prompt`), random numbers (`std.random`) |

## Where to look things up

- `docs/learn/tour.md`: the language by example; every block can be pasted
  into a scratch file.
- `docs/reference/`: the exact rules, the standard library, the tools.
- `examples/`: larger programs (an expression evaluator, a word counter).
