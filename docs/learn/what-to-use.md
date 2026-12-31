# What to use for what

Nox is young, so what you (or the model writing Nox for you) know from C,
Rust, Go or Python comes to mind first, and with it a hand-written thread
pool, option parser or PNG writer that is already there. This page says
which part of Nox does which job, when threads, an event loop or the
graphics card are worth it, and which habits to leave behind. Read it before
starting a program; the [book](../book/README.md) explains the rest.

## Before you write a helper

1. Look for the job in the table below. [More than a hundred
   everyday tasks](everyday.md) has the code of most of them, ready to copy.
2. Look at `lib/std.nox`, in the compiler's folder: it starts with a line for
   each part of the library, and each file in `lib/std/` starts with what it
   does and an example. [The same, on the web](https://neperion.github.io/noxlang/std/index.html).
3. Not there? Pictures (PNG, JPEG...), sound, fonts, windows, the graphics
   card and user interfaces are in three libraries, `media`, `gpu` and `ui`.
   They are never "installed", and nothing of them is in the compiler's
   folder: **`nox fetch` downloads one for your program**, as
   [shown below](#adding-a-library). Don't write a PNG file by hand because
   `std` has no PNG writer.
4. A C library needs no bindings: [import its header](../book/17-c-and-the-machine.md).

| The job | Use | Instead of |
|---|---|---|
| Command-line options, `--help` | `std.cli`: a struct, one field an option | a loop over the arguments |
| A growable list, text, a table, a set | `List(T)`, `String`, `HashMap(K, V)`, `HashSet(T)` | your own |
| A table or a set in order: the nearest key, all from here to there | `std.SortedMap(K, V)`, `std.SortedSet(T)` | sorting a list after each change |
| Many small numbers seen or not, the lowest free one | `std.BitSet` | a list of `bool` |
| What two sets share, or not | `set mut&.keep_only(other&)`, `remove_all`, `add_all`, `contains_all` | a loop with `contains` |
| Memory that all goes at once | `std.heap.ArenaAllocator` | freeing piece by piece |
| Sorting, searching a sorted list | `std.sort` | |
| First in, first out; the most urgent first | `std.Queue(T)`, `std.PriorityQueue(P, T)` | a list you take the first from |
| Building text | f-strings: `f"{name}: {n#>6}"`, `.allocate(a)` to keep one | joining pieces |
| Taking text apart | `text.lines()`, `split`, `tokenize`, `trim`, `std.ascii.Scanner`, `std.regex` | index arithmetic |
| All the parts at once, as a list | `line.split(","&).collect(a)`, after `lines` and `tokenize` too | a loop that appends |
| Changing or joining text | `text.replace(a, from, to)`, `parts.join(a, ", "&)` | |
| Is it in the list? | `names.has("nox"&)`, `ports.has(8080)` | a loop with a flag |
| Numbers from text | `i32.parse(text)`, `f64.parse(text)` | |
| JSON | `std.json`: into your structs and back, or piece by piece | |
| CSV | `std.csv` | splitting at the commas |
| Every file under a folder | `std.fs.walk` | |
| Making folders, copying files and folders | `fs.make_dirs`, `fs.copy_file`, `fs.copy_tree` | running `mkdir` or `cp` |
| The parts of a path | `std.path`: `parent`, `basename`, `stem`, `extension`, `join` | looking for `/` |
| Reading or writing a lot | `file.reader(s, buffer)`, `file.writer(s, buffer)` | a call for each line |
| gzip, zlib, zip and tar | `std.compress`, `std.archive` | |
| Hashes, signatures, random keys | `std.crypto` (`blake3`, `sha512`...), `std.random.os` | |
| Keeping a password | `std.crypto.password` | a hash made for speed (`sha256`) |
| An id nobody else has | `std.uuid` | |
| Dates and time zones | `std.time` | |
| Running another program | `std.process.run` | C's `system` |
| Building several programs, or with options | `programs` in `build.nox`, `nox build` ([tooling](../reference/tooling.md#programs)) | a shell script, a Makefile |
| Files made from others before a build | `steps` in `build.nox`: a Nox program ([tooling](../reference/tooling.md#steps)) | a script to remember to run |
| Fetching a web page | `std.http.Client` | running `curl` |
| Answering HTTP | `std.net`, `std.http.parse_request` and `BodyReader` | |
| Ctrl+C | `std.signal` | |
| Colours and keys in a terminal | `std.term` | |
| Messages for whoever runs it | `std.log` | |
| Doing the same to many items | `std.jobs`, `std.stream.Threaded` (next section) | your own threads and queue |
| Waiting for many things | tasks on a `Stream` (next section) | a thread each |
| Adding up or changing long lists of numbers | `Vec(8, f32)`, `std.math.vec` | one number at a time, C intrinsics |
| Complex numbers | `std.math.Complex` | a struct of your own |
| The same on millions of items, many times | `gpu` (`nox fetch`) | |
| Reading, writing and resizing pictures; sound | `media` (`nox fetch`) | a PNG writer or a decoder of your own |
| Text on a picture | `media` (`nox fetch`): fonts | a bitmap font of your own |
| A window, keyboard, mouse, gamepad | `media` (`nox fetch`) | SDL |
| Buttons, tables, text fields | `ui` (`nox fetch`) | |
| Tests, fuzzing | `std.testing` (`expect_near` for floats), `nox test`, `nox test --fuzz` | |

### Adding a library

Take a commit of it and let `nox` do the rest:

```sh
git ls-remote https://github.com/Neperion/media HEAD       # prints the newest COMMIT
nox fetch --save media https://github.com/Neperion/media/archive/COMMIT.tar.gz
```

This makes `build.nox` in your folder (or adds to the one in a folder above
it), and `image := import("media/image.nox");` works from then on: its
`image.png.encode(a, picture&)` gives the bytes of a PNG file. `gpu` and `ui`
come the same way. How each is used is in its README, on GitHub or in the
folder that was downloaded.

## Several things at once

First ask what the program does while it is slow. **Computing** wants every
core of the processor. **Waiting** (for sites, clients, timers) wants many
things under way, whatever the number of cores.

| The work | Use |
|---|---|
| Finished in a few milliseconds, or each step needs the one before | plain code |
| One big loop, or work that splits into more work | `std.jobs` |
| Many items, each read, worked on and maybe failing | tasks on `stream.Threaded` |
| Many clients or connections, each mostly silent | tasks on `stream.Evented` |
| The same arithmetic on millions of items, again and again | the graphics card |

All of them have a cost. Measured on four cores: a task on `Threaded` costs
about 5 µs to hand over and a job queued with `pool.spawn` about 1, so give
each at least ten times that to do. `pool.each` hands out a part of its loop
for next to nothing, but waking the workers takes a moment: a loop of a
square root an item was faster on the pool from about 100,000 items on (80 µs
of work), and slower with 30,000. When in doubt, time it: `nox build -O
safe`, not the debug build.

Write the procedure for **one** item first, taking a `Stream` if it waits,
knowing nothing of the others. The three programs below only differ in what
goes around it.

### One big loop

`pool.each` cuts `0..count` into jobs and waits for them all. Each job writes
only its own part of the result, so nothing needs a lock.

```nox
std := import("std.nox");
using std.prelude;
using std.testing;

// One job: the items from `start` up to `end`.
squares := proc(start: usize, end: usize, out: *mut []u64) {
    for x: in out[start..end], i: u64 in u64.from(start).. {
        x* = i * i;
    }
};

test_big_loop := proc() -> Result(Error) {
    a := std.testing.allocator;
    pool := try std.jobs.Pool.start(a, .{ });        // a worker for each core
    defer pool.stop();
    out := try a.alloc(u64, 1_000_000);
    defer a.free(out);
    try pool.each(out.len, 16_384, squares, out);
    try expect(out[999]* == 998_001);
    return .ok;
};
```

The last argument is handed to each job as it is: for several, make it a
struct or a tuple. To add something up, give each job a place of its own and
add the places after `each`. `pool.spawn` queues a single job, and a job may
spawn more.

Before more cores, look at the loop itself. Adding up floats one by one stays
one by one in the machine code too, since another order would round
differently. With `Vec` you choose that order: this sum took a quarter of the
time of the plain loop.

```nox
std := import("std.nox");
using std.prelude;
Eight := Vec(8, f32);

// The sum of mass / (x * x + 0.01).
pull := proc(x: *[]f32, mass: *[]f32) -> f32 {
    sum := Eight.splat(0);
    i: usize = 0;
    while i + 8 <= x.len {
        away := Eight.from(x[i..i + 8]);
        sum += Eight.from(mass[i..i + 8]) / (away * away + 0.01);
        i += 8;
    }
    total := sum.sum();
    while i < x.len {                                // the last few
        total += mass[i]* / (x[i]* * x[i]* + 0.01);
        i += 1;
    }
    return total;
};

main := proc() {
    x: [1003]f32 = [2.0].repeat(1003);
    mass: [1003]f32 = [4.01].repeat(1003);
    total := pull(x&, mass&);
    println(f"{total#.0}");
};
```

```output
1003
```

This wants each coordinate in a list of its own (`x`, `y`, `z`), not a list of
structs.

### Many files

Each file is a task, and gives its result or its error back. `async` on a
`Threaded` stream runs the call on the spot when every thread is busy, so
the program never opens a thousand files at once.

```nox
std := import("std.nox");
using std.prelude;
using std.testing;
Stream := std.Stream;
Digest := [32]u8;

// One file. It knows nothing about threads.
digest := proc(s: Stream, a: Allocator, path: *[]u8) -> Result(Error, Digest) {
    data := try std.fs.read_file(s, a, path);
    defer a.free(data);
    return std.crypto.blake3.hash(data);
};

// All of them, in order. A file that can't be read doesn't stop the others.
digests := proc(s: Stream, a: Allocator, paths: *[]*[]u8) -> Result(Error, *mut []?Digest) {
    out := try a.alloc(?Digest, paths.len);
    tasks: List(std.stream.Future(Result(Error, Digest))) = .{ };
    defer tasks mut&.drop(a);
    @failure defer a.free(out);
    try tasks mut&.reserve(a, paths.len);            // (so that `append` below can't fail)
    for path: in paths { try tasks mut&.append(a, s.async(digest, (s, a, path*))) }
    for task: in tasks.elems, to: in out {
        switch task.await(s) {
            .ok => d: do { to* = d }
            .err => e: do {
                to* = null;
                eprintln(f"skipped: {e.describe()}");
            }
        }
    }
    break @failure;
    return out;
};

test_files := proc() -> Result(Error) {
    a := std.testing.allocator;
    pool := std.stream.Threaded.new(a);
    defer pool mut&.drop();
    s := pool mut&.stream();
    dir := try std.fs.TempDir.create(s, a, "digests"&);
    defer dir mut&.drop(s, a);
    path := try dir&.join(a, "a.txt"&);
    defer a.free(path);
    try std.fs.write_file(s, path, "hello"&);

    found := try digests(s, a, [path, "no/such/file"&]&);
    defer a.free(found);
    try expect(found[0]*? == std.crypto.blake3.hash("hello"&) and found[1]* == null);
    return .ok;
};
```

### Waiting for many things, but not too many

A few workers take the next item until none is left. The number of workers
is how many are under way at once, whichever `Stream` runs them.

```nox
std := import("std.nox");
using std.prelude;
using std.testing;
Stream := std.Stream;

Work := struct { items: *mut []u32, next: std.atomic.Value(usize) };

// Stands for a request that takes a while.
ask := proc(s: Stream, x: u32) -> u32 {
    _ = s.sleep(10_000_000);
    return x * 2;
};

worker := proc(s: Stream, work: *mut Work) {
    while true {
        i := work*.next mut&.fetch_add(1, .relaxed);
        if i >= work*.items.len { return }
        work*.items[i]* = ask(s, work*.items[i]*);
    }
};

ask_all := proc(s: Stream, items: *mut []u32, at_once: usize) {
    work := Work{ .items = items, .next = .{ .raw = 0 } };
    others: std.stream.Group = .{ };
    for _ in 1..at_once {
        if others mut&.concur(s, worker, (s, work mut&)) == .err { break }
    }
    worker(s, work mut&);                            // the caller is one of them
    others mut&.wait(s);
};

test_waiting := proc() -> Result(Error) {
    loop := std.stream.Evented.new(std.testing.allocator);
    defer loop mut&.drop();
    s := loop mut&.stream();
    timer := std.time.Timer.start(s);
    items: [40]u32 = [3].repeat(40);
    ask_all(s, items mut&[..], 20);
    for x: in items { try expect(x == 6) }
    try expect(timer&.read(s) < 390_000_000);        // one after another: 400 ms
    return .ok;
};
```

Which `Stream` to make in `main`:

- `Evented` for a server, or anything that waits on sockets, pipes and
  timers. Its tasks share one thread, so what they share needs no lock, and
  thousands of them are cheap.
- `Threaded` for a program that opens many connections to other machines,
  such as a link checker or a crawler. Looking up a name and connecting
  still hold the whole thread, so on `Evented` one dead site would stop every
  other task. It is also the one for tasks that compute.
- `Stream.blocking()` for a program that does one thing at a time.

## The graphics card

A card does one simple thing to very many items at once. It pays off when

- the same arithmetic runs on millions of items (pixels, particles, grid
  cells, pairs of stars), with few decisions that differ between them, and
- the data stays on the card for many steps. Copying it there and back can
  take longer than the work: one pass over an array isn't worth it.

It doesn't for text, files, hash tables, sorting a few thousand items, or
anything where each step waits for the last. A program for other people's
computers also needs a way to run without a card: a kernel is an ordinary
procedure in the parts that matter, so write the arithmetic once and call it
from the kernel and from a loop in `std.jobs`.

Simulating 30,000 stars that all pull on each other is 900 million pairs a
step: a job for a card. The kernel is Nox, in the same file as the rest:

<!-- fragment -->
```nox
gpu := import("gpu");

Star := struct { at: Vec(3, f32), mass: f32 };

// Runs on the card, once for each star: the pull of all the others on it.
pull := proc.kernel(64)(stars: *[]Star, pulls: *mut []Vec(3, f32), id: gpu.Ids) {
    me := stars[id.global.x] orelse return;          // (past the last one)
    sum := Vec(3, f32).splat(0);
    for other: in stars {
        away := other*.at - me*.at;
        d2 := (away * away).sum() + 0.01;
        sum += away * (other*.mass / (d2 * std.math.sqrt(d2)));
    }
    pulls[id.global.x]* = sum;
};
```

`device.kernel(pull)` makes the kernel ready, `bind` gives it its buffers and
`pass.run` starts it; [gpu's page](https://github.com/Neperion/gpu) has the
rest. Keep one submission well under a second: the system resets a card that
doesn't answer.

The machine you build on needs no card. `nox fetch --save gpu ...` and
`nox build` work without one, and Linux can run the kernels on the processor
to test them (Mesa's `lavapipe`, in Debian's `mesa-vulkan-drivers`). So
"there is no card here" is no reason to leave the card out of a program meant
for a computer that has one.

## Habits to leave behind

| From | In Nox |
|---|---|
| C, C++: a `malloc` anywhere | take an `Allocator` parameter; `defer` the `free` on the next line |
| C: a return code, a global error | return `Result(E, T)`, pass it on with `try` |
| C: `-1`, `NULL` or `""` for "none" | `?T`, and `x? orelse ...` |
| C++, Rust: a class or trait for one use | a procedure; `T: type` where it must work for several types |
| Rust: `async fn` and a runtime | an ordinary procedure with a `Stream` parameter |
| Rust, C++: `Arc<Mutex<...>>` around everything | give each task its own part and put the parts together at the end |
| Go: `go f()` with nobody waiting | a `Group` or a `Future`, which is always waited for |
| Python: load it all, then loop | read a piece at a time through `io.Reader` |
| Python, Java: a string for each step | slices of the text you have; `f"..."` straight into a writer |
| JavaScript: a package for a small thing | `std` first |

Some things you may miss aren't there on purpose. **Nothing runs that you
can't see**: there are no operators, loops or conversions that call a
procedure of yours, no destructors and no exceptions. So a `for` goes over
arrays, slices and ranges, and an iterator is written out:

```nox
std := import("std.nox");
using std.prelude;

main := proc() {
    with it := "red green blue"&.tokenize() while it mut&.next()? => word: {
        println(f"{word}");
    }
};
```

## Before you hand it over

```sh
nox fmt main.nox               # the one format
nox check main.nox             # warnings too: a blocking call in a task, a lock held while waiting
nox test main.nox              # std.testing.allocator fails a test that leaks
nox build main.nox -O safe     # fast, and a mistake still stops the program
```

`-O fast` leaves the checks out; measure whether you need it. With threads,
also run the tests with `--sanitize=thread` (Linux and macOS).
