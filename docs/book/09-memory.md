# 9. Memory

Every value lives somewhere. So far, everything lived in a procedure's
local variables, on the **stack**: memory that appears when the procedure
is called and disappears when it returns, for free. This chapter is about
memory whose size or lifetime the stack can't handle: the **heap**, and
the discipline Nox uses to manage it without a garbage collector and
without destructors.

## Allocators

In Nox, memory is requested from an **allocator**, an
`std.mem.Allocator` value, and every procedure that allocates takes one
as a parameter. There is no global `malloc` that code calls behind your
back: if a procedure's signature has no allocator, it doesn't allocate.
(This is Zig's convention, and the standard library follows it
everywhere.)

```nox
std := import("std.nox");
using std.prelude;
using std.testing;

// A new string: `text` repeated `n` times.
repeat := proc(a: Allocator, text: *str, n: usize) -> Result(AllocError, *mut str) {
    out := try a.alloc(u8, text.len * n);       // n * len bytes, or an error
    for i: in 0..n {
        out[i * text.len..(i + 1) * text.len] = text;
    }
    return (*mut str).from(out);                // text again (checked in debug builds)
};

test_allocate := proc() -> Result(Error) {
    a := std.testing.allocator;
    s := try repeat(a, "ab"&, 3);
    defer a.free(s);                            // given back when the test ends
    try expect(s.eq("ababab"&));
    return .ok;
};
```

The allocator's methods:

| Method | Does |
|---|---|
| `a.alloc(T, n)` | memory for `n` values of type `T`: a `*mut []T`, undefined contents |
| `a.free(slice)` | gives it back |
| `a.create(T)` | memory for one `T`: a `*mut T` |
| `a.destroy(ptr)` | gives that back |
| `a.realloc(slice, n)` | the same values in memory for `n` (maybe moved) |
| `a.dupe(slice)` | a copy of a slice in new memory |

Allocating can fail (`AllocError.out_of_memory`), so every method that gives
memory returns a `Result`, and code that allocates is fallible code: `try`
passes the failure on. That's not paranoia: on a small device, or with a
fixed-size buffer as below, running out is an everyday event.

## Which allocator?

The standard library has several, all behind the same `Allocator`
interface, so the code that uses memory doesn't care where it comes
from:

```nox
std := import("std.nox");
using std.prelude;
using std.testing;

shout := proc(a: Allocator, text: *str) -> Result(AllocError, *mut str) {
    out := try a.dupe_str(text);                // a copy, `*mut str`
    out.to_upper_ascii();
    return out;
};

test_allocators := proc() -> Result(Error) {
    // std's heap: general purpose
    big := try shout(std.heap.allocator, "hello"&);
    std.heap.allocator.free(big);

    // carves allocations out of a buffer you own: no heap at all
    buffer: [16]u8;
    fixed := std.heap.FixedBufferAllocator.new(buffer mut&[..]);
    small := fixed mut&.allocator();
    _ = try shout(small, "twelve chars"&);
    try expect(shout(small, "too much now"&) == .err);   // the buffer is full

    // many small allocations, freed all at once
    arena := std.heap.ArenaAllocator.new(std.testing.allocator);
    defer arena mut&.drop();
    temp := arena mut&.allocator();
    for _ in 0..100 {
        _ = try shout(temp, "never freed one by one"&);
    }
    return .ok;
};
```

- `std.heap.allocator`: std's own heap, on pages it asks the system for
  (no C library needed). The usual choice for a program's long-lived
  data. `std.heap.c_allocator` is the C library's `malloc` and `free`,
  for a program that links C anyway (and under AddressSanitizer, which
  checks it).
- `FixedBufferAllocator`: allocations from a buffer you provide, often a
  local array. Nothing touches the heap; when the buffer is full,
  allocations fail.
- `ArenaAllocator`: allocations from a growing set of chunks, *freed all
  at once* by `drop`; individual `free`s do nothing. Perfect for work
  with a clear end: a request, a frame, a compiler pass.
- `DebugAllocator`: wraps another allocator and checks how it's used:
  freeing twice, freeing what it didn't give, freeing with the wrong
  size, all panic; `drop` reports leaks. In debug and safe builds, new
  and freed memory is filled with `0xAA` bytes, so reading what was never
  written, or was already freed, shows obvious garbage. Freed blocks are
  also held back for a while (the last 64 frees, up to 1 MB) before the
  memory can be reused, and when one is finally released, anything but
  `0xAA` in it panics as a write after free. Set `quarantine_frees = 0`
  where memory is tight. For more, build with `--sanitize`
  (AddressSanitizer reports a use after free where it happens).
- `std.testing.allocator`: a debug allocator for tests. A test that
  doesn't free everything it allocated **fails**, with the leaks listed.
- `FallbackAllocator`: from a second allocator once the first has no more,
  and it says so (`fell_back()`): a budget for a part of a program, or a
  buffer that is nearly always large enough.
- `FailingAllocator`: succeeds `n` times, then fails: for testing that
  your code handles running out of memory.

An allocator is a small struct, a context and a table of procedures, so
writing your own is ordinary code; chapter 15 shows one.

## `defer`: freeing next to allocating

Nox has no destructors: nothing runs automatically when a variable goes
out of scope. What it has is `defer` (chapter 4), and the habit of
writing the release right after the acquisition:

<!-- fragment -->
```nox
s := try repeat(a, "ab"&, 3);
defer a.free(s);
```

The two lines are next to each other, so a reader sees at a glance that
`s` is freed, and the `defer` runs however the block ends, including an
early `return` or a `try` that fails.

When cleanup should only happen on *failure* (you built something to
return it, but a later step failed), cancel a labeled defer on success:

```nox
std := import("std.nox");
using std.prelude;
using std.testing;

Pair := struct { left: *mut str, right: *mut str };

make_pair := proc(a: Allocator, l: *str, r: *str) -> Result(AllocError, Pair) {
    left := try a.dupe_str(l);
    @undo defer a.free(left);                   // only if we don't get to the end
    right := try a.dupe_str(r);                 // if this fails, `left` is freed
    break @undo;                                // success: keep `left`
    return .{ .left = left, .right = right };
};

test_pair := proc() -> Result(Error) {
    a := std.testing.allocator;
    p := try make_pair(a, "x"&, "y"&);
    defer a.free(p.left);
    defer a.free(p.right);
    try expect(p.left.eq("x"&) and p.right.eq("y"&));
    return .ok;
};
```

Why not destructors? They make freeing invisible: a line that looks like
nothing (a `}`) runs code, sometimes a lot of it, and to know which,
you need to know the types of every variable in scope. In exchange they
make forgetting impossible. Nox chooses visibility, and relies on the
testing allocator to catch what's forgotten: a leak is a failing test.

## Types that own memory: `new` and `drop`

A type that holds allocated memory follows a convention: `T.new(...)`
(or a literal `.{ }`) makes one, `x mut&.drop(...)` frees what it holds.
Containers take the allocator at each call rather than storing it:

```nox
std := import("std.nox");
using std.prelude;
using std.testing;

test_list := proc() -> Result(Error) {
    a := std.testing.allocator;
    squares: List(u64) = .{ };                  // empty: nothing allocated yet
    defer squares mut&.drop(a);
    for i: u64 in 1..=10 {
        try squares mut&.append(a, i * i);      // may allocate: takes `a`
    }
    try expect(squares.elems.len == 10 and squares.elems[9]* == 100);
    return .ok;
};
```

Here is a type of your own that owns memory:

```nox
std := import("std.nox");
using std.prelude;
using std.testing;

// A fixed-size grid of cells, allocated once.
Grid := struct {
    cells: *mut []u8,
    width: usize,
};

Grid.new := proc(a: Allocator, width: usize, height: usize) -> Result(AllocError, Self) {
    cells := try a.alloc(u8, width * height);
    for c: in cells { c* = '.' }
    return .{ .cells = cells, .width = width };
};

Grid.set := proc(this: *mut Self, x: usize, y: usize, value: u8) {
    this*.cells[y * this*.width + x]* = value;
};

Grid.drop := proc(this: *mut Self, a: Allocator) {
    a.free(this*.cells);
    this* = undefined;                          // see below
};

test_grid := proc() -> Result(Error) {
    a := std.testing.allocator;
    g := try Grid.new(a, 4, 3);
    defer g mut&.drop(a);
    g mut&.set(1, 2, '#');
    try expect(g.cells[9]* == '#' and g.cells.len == 12);
    return .ok;
};
```

### Use after `drop` is a compile error

The last line of `Grid.drop`, `this* = undefined;`, is more than
tidiness. When a procedure ends by making what its pointer parameter
points to undefined, the compiler remembers it, and at every call it
marks the variable you passed as undefined too. Reading it afterwards is
then the same error as reading a variable that was never assigned:

<!-- fragment -->
```nox
names: List(*str) = .{ };
names mut&.drop(a);
println(names.elems.len);
```

```text
error: 'names' is used after it was made undefined
```

Every `drop` in the standard library ends that way, so this whole class
of use-after-free bug is caught at compile time when it happens within
one procedure. `free` and `destroy` do the same for the variable you pass
them: they end with `items = undefined;`, which makes the argument
undefined at each call, so freeing the same slice twice, or reading a
node after `a.destroy(node)`, is an error too. A procedure of yours that
frees its parameter can end with the same line. Assigning the variable
again (`names = .{ };`) makes it usable again.

The compiler follows a dropped value to every use it can see in the
procedure: a field (`this*.names mut&.drop(a);`, then `this*.names`), the
next turn of a loop, and a call that reads it, such as
`names mut&.append(a, "ada"&)` or a second `drop`.

A `defer` doesn't get around this. The value of a `return` is made before
the `defer`s run, so a pointer into memory that one of them frees would
reach the caller dangling, and that is an error too:

<!-- fragment -->
```nox
all_names := proc(a: Allocator) -> Result(Error, *[]*str) {
    names: List(*str) = .{ };
    defer names mut&.drop(a);
    try names mut&.append(a, "ada"&);
    return names.elems;
};
```

```text
error: returns memory that is freed when 'all_names' returns
```

So is reading a copy of the pointer (`s := names.elems;`) after the
`drop`. In `debug` and `safe` builds, freed memory is also overwritten
with `0xAA`, so the cases the compiler can't see (a pointer kept in a
struct, or used in another procedure) show up as obviously wrong values
instead of plausible stale ones.

## Lifetimes: what the compiler checks

A pointer is only valid while the memory it points to is. Nox doesn't have
Rust's borrow checker, which proves that for every pointer at the price of
annotations and some rejected correct programs. It checks these cases, which
it can see in the code of one procedure:

1. **Returning the address of a local** (or of a parameter, or a
   part of one), directly, through a variable holding it, or through a
   call that hands back what it was given: `return x&;`,
   `return buffer&[0..n];`, `q := x&; return q;`, `return first(x&[..]);`
   when `first` only ever returns a part of its argument.
2. **Storing a local's address where it outlives the procedure**: in a
   global or a `static`, or through a pointer parameter (`h*.next = x&;`)
   when nothing after that changes what `h` points to.
3. **Using a pointer into a container after a call that may move its
   memory**, later in the procedure:

<!-- fragment -->
```nox
m: HashMap(u32, u32) = .{ };
try m mut&.put(a, 1, 10);
p := m&.get_ptr(1)?;
try m mut&.put(a, 2, 20);           // may grow the table, and move it
println(f"{p*}");
```

```text
error: 'p' may point to memory 'm' no longer has
```

The third rule uses a simple signal: a call that takes an allocator may
reallocate, so pointers taken before it are suspect. Get the pointer again
after the call. It follows the paths: a call in one branch of an `if`
makes the pointer suspect after the `if`, not in the other branch. How the
pointer was taken makes no difference (`m&.get_ptr(1)? orelse return .ok`,
`if m&.get_ptr(1)? => p:`, a copy of `p`), and a loop over a container is
a pointer into it too, so growing it on the way is the same mistake:

<!-- fragment -->
```nox
for x: in list.elems {
    try list mut&.append(a, x* * 2);
}
```

```text
error: the loop goes over items that may have moved
```

Go over the places instead (`for i: usize in 0..list.elems.len`): the
end of the range is read once, and `list.elems[i]` looks in the memory the
list has now.

Two more follow the same idea:

4. **Using a pointer to a block's local after the block**:
   `if c { y := 3; p = y&; }` then `p*` once the block has ended.
5. **A thread holding a local's address that isn't joined**:
   `t := try Thread.spawn(a, work, (total mut&,));` needs a `t.join()`
   later in the procedure; dropping `t` or detaching it is an error,
   since `total` is gone once the procedure returns (chapter 16).

Everything else compiles. So the habits matter:

- **Keep ownership simple.** One owner per allocation, and the owner
  frees it. Write down who owns what in comments when it isn't obvious.
- **Prefer indices to pointers** into containers that grow
  (chapter 7's evaluator did).
- **Use arenas** for groups of allocations that live and die together:
  one `drop`, nothing to track individually.
- **Run tests with the testing allocator**, and debug builds with
  `DebugAllocator`: leaks, double frees and wrong frees are found there.

## Exercises

1. Remove the `defer a.free(s);` from `test_allocate` and run the test.
   Read the report.
2. Write `concat(a, x: *str, y: *str) -> Result(AllocError, *mut str)`.
   Test it with a `FailingAllocator` that fails at once, and check that
   it returns the error.
3. Give `Grid` a method `resize(this, a, width, height)` that keeps the
   cells that still fit. Which `Allocator` method helps, and when doesn't
   it?
