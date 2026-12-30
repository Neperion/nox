# 15. The standard library

`import("std.nox")` gives the standard library, which is written in Nox.
This chapter is a guided tour of the parts most programs use; the [guide to
the standard library](../reference/stdlib.md) covers the rest, and [the
library, name by name](https://neperion.github.io/noxlang/std/index.html)
every procedure and type, and [what to use for what](../learn/what-to-use.md)
goes from the job to the part that does it. Three conventions hold throughout, and knowing them makes the rest predictable:

- **Whatever allocates takes an `Allocator`** (chapter 9), at each call.
  Containers don't store one.
- **Whatever waits takes a `Stream`**: files, processes, the network,
  sleeping, clocks. Chapter 16 explains why; until then,
  `std.Stream.blocking()` is the stream that simply waits.
- **Whatever can fail returns a `Result`** with a precise error union,
  and every one of those errors converts into `std.Error`, so `try` works
  on all of them in a procedure returning `Result(Error, T)`.

## Collections

`List(T)` is a growable array, `HashMap(K, V)` a hash table. Both start
empty with `.{ }` and are freed with `drop(a)`.

```nox
std := import("std.nox");
using std.prelude;
using std.testing;
sort := std.sort;

test_collections := proc() -> Result(Error) {
    a := std.testing.allocator;

    words: List(*str) = .{ };
    defer words mut&.drop(a);
    with it := "the cat sat on the mat"&.tokenize() while it mut&.next()? => w: {
        try words mut&.append(a, w);
    }
    try expect(words.elems.len == 6);

    counts: HashMap(*str, u32) = .{ };
    defer counts mut&.drop(a);
    for w: in words.elems {
        entry := try counts mut&.get_or_put(a, w*);
        if !entry.found_existing { entry.value* = 0 }
        entry.value* += 1;
    }
    try expect(counts&.get("the"&)? == 2 and counts&.get("dog"&) == null);

    sort.sort_by(words.elems, proc(x:, y:) -> { return x.order(y) == .less });
    try expect(words.elems[0]*.eq("cat"&) and words.elems[5]*.eq("the"&));

    line := try words.elems.join(a, "-"&);       // new memory
    defer a.free(line);
    try expect(line.eq("cat-mat-on-sat-the-the"&));
    return .ok;
};
```

`List(T)` has `append`, `extend` (a slice), `insert`, `pop`, `remove`
(keeping order), `swap_remove`, `truncate`, `clear`, `reserve`, `last`,
`clone`; its items are the slice `list.elems`. `HashMap(K, V)` has `put`,
`get`, `get_ptr`, `get_or_put`, `contains`, `remove`, `count` and
`iterator()`. Keys are hashed and compared by their contents, so string
keys and struct keys work with nothing to write.

`std.sort` has `sort` (by `<`), `sort_by(items, less_than)`,
`insertion_sort_by` (stable), `is_sorted` and `binary_search`.

## Readers and writers

Output goes through a `Writer`, input comes through a `Reader`: small
structs holding a buffer and a table of procedures, so the same code
writes to a file, to memory or to a socket. (This is Zig 0.15's design.)

```nox
std := import("std.nox");
using std.prelude;
using std.testing;
io := std.io;

// Writes a small report to any writer.
report := proc(w: *mut io.Writer, items: *[]u32) -> Result(io.WriteError) {
    total: u32 = 0;
    for x: in items, i: in 0.. {
        try w.print(f"item {i}: {x*#>4}\n");
        total += x*;
    }
    try w.print(f"total: {total}\n");
    try w.flush();
    return .ok;
};

test_writers := proc() -> Result(Error) {
    a := std.testing.allocator;
    out := io.Allocating.new(a);                  // into memory that grows
    defer out mut&.drop();
    try report(out.writer mut&, [7, 42]&);
    try expect(out&.written().eq("item 0:    7\nitem 1:   42\ntotal: 49\n"&));

    buf: [8]u8;
    small := io.Writer.fixed(buf mut&[..]);       // into a fixed buffer
    try expect(report(small mut&, [7, 42]&) == .err);   // doesn't fit: .no_space

    r := io.Reader.fixed("first line\nsecond\n"&);
    first := (try r mut&.take_line())?;
    try expect(first.eq("first line"&));
    return .ok;
};
```

A `Writer` has `write_all`, `write_byte`, `print` (an f-string, formatted
straight into its buffer), `write_int(value, endian)`, and `flush`, which
sends what's buffered. A `Reader` has `read`, `read_exact`, `take_line`,
`take_delimiter`, `take_int(T, endian)`, `peek`, `discard`, `read_to_end(a)`
and `stream_to(writer)`.

`print` and `println` write to standard output through a buffer that's
flushed at the end of each call when the output is a terminal, and at
exit otherwise. `std.io.read_line(a)` reads a line typed by the user.

## Files

```nox
std := import("std.nox");
using std.prelude;
fs := std.fs;

main := proc() -> Result(Error) {
    s := std.Stream.blocking();
    a := std.heap.allocator;
    try fs.make_dir(s, "book_demo"&);
    try fs.write_file(s, "book_demo/a.txt"&, "alpha\n"&);
    try fs.write_file(s, "book_demo/b.txt"&, "beta\n"&);

    text := try fs.read_file(s, a, "book_demo/b.txt"&);
    defer a.free(text);
    print(f"b.txt holds {text#s}");               // bytes, shown as text

    count := 0;
    dir := try fs.Dir.open(s, "book_demo"&);
    while (try dir mut&.next(s))? => entry: {
        if entry.kind == .file { count += 1 }
    }
    dir mut&.close(s);
    println(f"{count} files");

    try fs.delete_file(s, "book_demo/a.txt"&);
    try fs.delete_file(s, "book_demo/b.txt"&);
    try fs.delete_dir(s, "book_demo"&);
    return .ok;
};
```

```output
b.txt holds beta
2 files
```

`fs.File` gives finer control: `File.open`, `File.create`, `read`,
`write_all`, `seek_to`, `size`, and `writer(s, buffer)`/`reader(s, buffer)`
for buffered access (the tour shows them). `fs.walk(s, a, root)` visits a
whole tree, `fs.make_dirs` makes a folder with those above it, and
`fs.copy_file` and `fs.copy_tree` copy. `std.path` takes paths apart and puts them together, without
touching the disk: `join`, `basename`, `parent`, `extension`, `stem`,
`is_absolute`.

## Processes and the environment

```nox
std := import("std.nox");
using std.prelude;
using std.testing;
builtin := import("builtin");

test_process := proc() -> Result(Error) {
    if builtin.target.os == .windows { return skip("uses echo"&) }
    s := std.Stream.blocking();
    a := std.testing.allocator;
    r := try std.process.run(s, a, ["echo"&, "hello"&]&[..], .{ });
    defer r mut&.drop(a);
    try expect(r.term == .{ .exited = 0 } and r.stdout.eq("hello\n"&));
    try expect(std.os.getenv("PATH"&) != null);
    return .ok;
};
```

`process.run` runs a program to its end and collects its output;
`process.Child.spawn` starts one with pipes you read and write while it
runs. `std.os` has the environment (`getenv`, `setenv`, `env_vars`),
`args()` (as bytes, also given to `main` if it takes `argv: *[]*[]u8`) and `exit`.

## JSON

`std.json` parses into a tree of values, or straight into your own types
by reflection (chapter 13), and writes any value back:

```nox
std := import("std.nox");
using std.prelude;
using std.testing;
json := std.json;

Package := struct {
    name: *str,
    version: u32,
    tags: *[]*str,
    private: bool = false,
};

test_json := proc() -> Result(Error) {
    a := std.testing.allocator;
    text := `{"name": "nox", "version": 3, "tags": ["lang", "c"]}`&;
    parsed := try json.parse(Package, a, text);
    defer parsed mut&.drop();                    // frees everything at once
    p := parsed.value;
    try expect(p.name.eq("nox"&) and p.version == 3 and p.tags.len == 2 and !p.private);

    out := std.io.Allocating.new(a);
    defer out mut&.drop();
    try json.write(out.writer mut&, p);
    try expect(out&.written().starts_with(`{"name":"nox"`&));
    return .ok;
};
```

Missing fields take their defaults, unknown fields are skipped, and a
mismatch is a precise `json.ParseError` (`missing_field`, `type_mismatch`,
the byte offset of a syntax error, ...).

A document too big to hold, or one arriving over a socket, is read a
piece at a time. `json.read(T, a, reader)` is `parse` from an
`io.Reader`. A `json.Scanner` goes further: it hands out tokens and
reads one value at a time, so a long array of records needs memory for
one record. A `json.WriteStream` writes the same way:

```nox
std := import("std.nox");
using std.prelude;
using std.testing;
json := std.json;

Point := struct { x: i32, y: i32 };

test_json_streaming := proc() -> Result(Error) {
    a := std.testing.allocator;
    reader := std.io.Reader.fixed(`[{"x": 1, "y": 2}, {"x": 3, "y": 4}]`&);
    scanner := json.Scanner.new(a, reader mut&);
    defer scanner mut&.drop();

    out := std.io.Allocating.new(a);
    defer out mut&.drop();
    w := json.WriteStream.new(out.writer mut&, 0);
    try w mut&.begin_array();

    if try scanner mut&.next() != .array_begin {
        return .{ .json = .type_mismatch };
    }
    while try scanner mut&.peek() != .array_end {
        p := try scanner mut&.read(Point, a);    // one record at a time
        try w mut&.value(p.x + p.y);
    }
    try w mut&.end_array();
    try expect_equal_strings("[3,7]"&, out&.written());
    return .ok;
};
```

`peek()` looks at the next token without taking it, `skip()` passes over
a value, and a string or number longer than `max_value_len` (4 MiB) is an
error rather than a way to run the program out of memory.

## Random numbers and time

```nox
std := import("std.nox");
using std.prelude;
using std.testing;
random := std.random;

test_random := proc() -> Result(Error) {
    gen := random.Xoshiro256.new(42);              // the same seed, the same numbers
    r := gen mut&.random();
    die := r.range(u32, 1, 7);                     // 1 to 6
    try expect(die >= 1 and die <= 6);
    cards := [1, 2, 3, 4, 5];
    r.shuffle(cards mut&[..]);
    sum := 0;
    for c: in cards { sum += c }
    try expect(sum == 15);
    key: [16]u8;
    random.os.bytes(key mut&[..]);                 // from the OS: for secrets
    s := std.Stream.blocking();
    timer := std.time.Timer.start(s);
    _ = s.sleep(1_000_000);
    try expect(timer&.read(s) >= 1_000_000);       // nanoseconds
    return .ok;
};
```

`Random` is an interface like `Allocator`: code that needs randomness
takes a `Random` and works with any source.

## Your own allocator

Chapter 9 promised one. An `Allocator` is a context (`ctx`, a
`usize`) and a pointer to a table of three procedures, `alloc`, `resize`
and `free`. Here is one that counts the bytes in use, passing the work on
to another allocator:

```nox
std := import("std.nox");
using std.prelude;
using std.testing;
mem := std.mem;

Counting := struct {
    child: Allocator,
    in_use: usize = 0,
    peak: usize = 0,
};

counting_vtable := mem.AllocatorVTable{
    .alloc = counting_alloc&,
    .resize = counting_resize&,
    .free = counting_free&,
};

Counting.allocator := proc(this: *mut Self) -> Allocator {
    return .{ .ctx = usize.from(this), .vtable = counting_vtable& };
};

of := proc(ctx: usize) -> *mut Counting { return (*mut Counting).from(ctx) };

note := proc(c: *mut Counting, added: usize, removed: usize) {
    c*.in_use = c*.in_use + added - removed;
    if c*.in_use > c*.peak { c*.peak = c*.in_use }
};

counting_alloc := proc(ctx: usize, len: usize, alignment: usize) -> ?[*mut]u8 {
    c := of(ctx);
    p := c*.child.vtable*.alloc*(c*.child.ctx, len, alignment)? orelse return null;
    note(c, len, 0);
    return p;
};

counting_resize := proc(ctx: usize, memory: *mut []u8, alignment: usize, new_len: usize) -> ?[*mut]u8 {
    c := of(ctx);
    p := c*.child.vtable*.resize*(c*.child.ctx, memory, alignment, new_len)? orelse return null;
    note(c, new_len, memory.len);
    return p;
};

counting_free := proc(ctx: usize, memory: *mut []u8, alignment: usize) {
    c := of(ctx);
    c*.child.vtable*.free*(c*.child.ctx, memory, alignment);
    note(c, 0, memory.len);
};

test_counting := proc() -> Result(Error) {
    counter := Counting{ .child = std.testing.allocator };
    a := counter mut&.allocator();
    xs: List(u64) = .{ };
    for i: u64 in 0..100 { try xs mut&.append(a, i) }
    try expect(counter.in_use >= 800);
    xs mut&.drop(a);
    try expect(counter.in_use == 0 and counter.peak >= 800);
    return .ok;
};
```

The table is a constant, built once; the context is the address of the
`Counting` struct, turned into a `usize` and back. That's all an
interface is in Nox: no `dyn`, no vtable generated behind your back, and
nothing a C programmer wouldn't recognize. `std.random.Random`,
`std.io.Writer` and `std.Stream` are built the same way.

## Exercises

1. Write a word-frequency program: read a file given on the command line,
   count words in a `HashMap`, and print the ten most frequent, sorted.
   (`examples/wordfreq.nox` is one answer; write yours first.)
2. Write `save(s, path, value: T)` and `restore(T, s, a, path)` using
   `std.json` and `std.fs`, and test them with a struct of your own.
3. Make `Counting` print a line for every allocation larger than a
   threshold. Where does the threshold go?
