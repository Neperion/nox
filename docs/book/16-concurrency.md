# 16. Concurrency

Doing several things at once comes in two flavours that are easy to mix
up. **Parallelism** is using several CPUs to finish work sooner: threads.
**Concurrency** is having several things *in progress* at once, mostly
waiting: a server with ten thousand connections, a program fetching five
files. Nox has threads for the first, and `Stream` for the second; this
chapter covers both, starting with threads because `Stream` builds on
them.

## Threads

```nox
std := import("std.nox");
using std.prelude;
using std.testing;
thread := std.thread;
atomic := std.atomic;

// Sums the integers in [lo, hi) and adds the result to `total`.
partial_sum := proc(lo: u64, hi: u64, total: *mut atomic.Value(u64)) {
    sum: u64 = 0;
    for i: u64 in lo..hi { sum += i }
    _ = total.fetch_add(sum, .acq_rel);
};

test_threads := proc() -> Result(Error) {
    a := std.testing.allocator;
    total: atomic.Value(u64) = .{ .raw = 0 };
    workers: [4]thread.Thread;
    for w: in workers mut&, i: u64 in 0.. {
        w* = try thread.Thread.spawn(a, partial_sum, (i * 250_000, (i + 1) * 250_000, total mut&));
    }
    for w: in workers { w.join() }
    try expect(total&.load(.acquire) == 499_999_500_000);
    return .ok;
};
```

`Thread.spawn(a, f, (args...))` runs `f(args...)` on a new OS thread.
A closure can't outlive the procedure that makes it (chapter 5), so the
procedure and a tuple of its arguments travel separately; the allocator holds a copy of the arguments
until the thread has started. `join` waits for the thread to end. A
thread given the address of a local, like `total` here, must be joined
in the procedure that started it, which is what keeps that address
valid: forgetting the `join`, or detaching the thread, is a compile error.

Threads share memory, and two threads writing the same memory without
coordination is a **data race**: undefined behaviour. The tools to
coordinate:

- `std.atomic.Value(T)`: an integer, bool or pointer read and written
  atomically (`load`, `store`, `swap`, `cmpxchg`, `fetch_add`, ...), with
  an explicit memory order (`.relaxed`, `.acquire`, `.release`,
  `.acq_rel`, `.seq_cst`). Above, each thread adds its result with one
  `fetch_add`.
- `std.thread.Mutex`: a lock (`lock`, `unlock`, `try_lock`) protecting
  data that's more than one word. `Condition` lets a thread sleep until
  another signals it.
- `std.atomic.SpinLock`: a lock for very short critical sections.

For many short pieces of work, `std.jobs` keeps the threads: a `Pool` has
a worker per CPU, `pool.spawn(group mut&, f, (args...))` queues a job, and
`pool.wait(group mut&)` returns when the group's jobs are done
([the guide to the library](../reference/stdlib.md) has the rest). A
program with a window can't wait: its jobs leave their results in a list
behind a `Mutex`, which the window's thread looks at in each frame (ui's
`examples/batch.nox`).

Nox catches one race at compile time: a local handed to a thread as
`*mut` belongs to that thread until `t.join()`, so reading it, writing
it or handing it to a second thread before then is an error. A local
holding an atomic or a lock, like `total` above, is exempt: it exists to
be shared. Beyond that, Nox has no `Send` and `Sync` as Rust does, and
the discipline is the C one: share as little as possible, protect what
you share, and run the tests with `--sanitize=thread` (Linux and macOS).

## Waiting is the hard part

Most programs that "do several things at once" aren't busy computing:
they're waiting, for disks, networks, timers, other programs. A thread
per wait is simple but heavy (each has a stack of megabytes, and the OS
schedules them all). The alternative most languages took is `async`
functions: functions the compiler turns into state machines that can
pause at each `await`. Their drawback is famous: **function colours**.
An `async` function can only be awaited from another `async` function,
so async-ness spreads through a codebase, and every library comes in two
versions, blocking and async.

Nox takes Zig 0.16's route instead. There are no async functions. Every
procedure that waits takes a **`Stream`** parameter, and the stream
decides *how* waiting happens. The same code runs one thing at a time,
on a pool of threads, or on an event loop, depending only on the stream
the program's `main` creates.

```nox
std := import("std.nox");
using std.prelude;
using std.testing;
Stream := std.Stream;

// Waits `ms` milliseconds, then gives back `ms`: a stand-in for a download.
fetch := proc(s: Stream, ms: u64) -> u64 {
    _ = s.sleep(ms * 1_000_000);
    return ms;
};

// Two fetches that may overlap: knows nothing about how.
both := proc(s: Stream) -> u64 {
    a := s.async(fetch, (s, u64.from(300)));
    b := s.async(fetch, (s, u64.from(300)));
    return a mut&.await(s) + b mut&.await(s);
};

elapsed_ms := proc(s: Stream, start: i64) -> i64 {
    return (s.now(.monotonic) - start) / 1_000_000;
};

test_three_ways := proc() -> Result(Error) {
    a := std.testing.allocator;

    one := Stream.blocking();                     // one thing at a time
    t := one.now(.monotonic);
    try expect(both(one) == 600 and elapsed_ms(one, t) >= 600);

    pool := std.stream.Threaded.new(a);           // a pool of threads
    defer pool mut&.drop();
    threads := pool mut&.stream();
    t = threads.now(.monotonic);
    try expect(both(threads) == 600 and elapsed_ms(threads, t) < 600);

    loop := std.stream.Evented.new(a);            // one thread, fibers
    defer loop mut&.drop();
    fibers := loop mut&.stream();
    t = fibers.now(.monotonic);
    try expect(both(fibers) == 600 and elapsed_ms(fibers, t) < 600);
    return .ok;
};
```

`both` is written once. With `Stream.blocking()`, `s.async` just runs
the call then and there, and the two fetches take 600 ms in a row. With
`Threaded`, each runs on a pool thread and they overlap. With `Evented`,
both run in the calling thread, each on a small stack of its own (a
*fiber*): when one sleeps, the loop switches to the other, and when every
fiber is waiting, the loop sleeps until the OS says one can go on (on
Linux the kernel even does the reads itself, through io_uring; on
Windows, through an I/O completion port; on macOS and FreeBSD the loop
asks kqueue).

## The vocabulary

- `s.async(f, (args...))` starts `f(args...)` *maybe* at the same time as
  what follows, and gives a `Future(R)`. "Maybe" is the point: it must be
  correct even if it runs right away, which is what makes the blocking
  stream legal.
- `s.concur(f, (args...))` starts it *certainly* at the same time, or
  fails with `.unavailable`. Use it when correctness depends on it: a
  server's accept loop must run next to the code handling clients.
- `fut mut&.await(s)` waits for the result. Every future is awaited or
  cancelled exactly once (its memory is released then).
- `fut mut&.cancel(s)` asks the task to stop, then waits for it: the
  task's `s.sleep` returns `.canceled`, a network read or accept it's
  blocked in returns `.canceled`, and `s.canceled()` becomes true for
  loops that check.
- `fut&.is_done(s)` asks without waiting; `fut mut&.wait_for(s, ns)`
  waits at most `ns` nanoseconds (null on timeout).
- `s.select((a mut&, b mut&))` waits for the first of several futures and
  gives its index.
- A `Group` starts any number of tasks and waits for (or cancels) them
  together.

```nox
std := import("std.nox");
using std.prelude;
using std.testing;
Stream := std.Stream;
atomic := std.atomic;

nap := proc(s: Stream, ms: u64) -> u64 {
    _ = s.sleep(ms * 1_000_000);
    return ms;
};

// Counts until cancelled.
ticker := proc(s: Stream, count: *mut atomic.Value(u32)) -> u32 {
    n: u32 = 0;
    while s.sleep(1_000_000) == .ok {
        n += 1;
        count.store(n, .release);
    }
    return n;
};

add := proc(total: *mut atomic.Value(u64), x: u64) {
    _ = total.fetch_add(x, .acq_rel);
};

test_vocabulary := proc() -> Result(Error) {
    loop := std.stream.Evented.new(std.testing.allocator);
    defer loop mut&.drop();
    s := loop mut&.stream();

    // the first of two
    slow := s.async(nap, (s, u64.from(500)));
    fast := s.async(nap, (s, u64.from(5)));
    try expect(s.select((slow mut&, fast mut&)) == 1);
    try expect(fast mut&.await(s) == 5);
    _ = slow mut&.cancel(s);                     // not needed anymore

    // a timeout
    again := s.async(nap, (s, u64.from(500)));
    try expect(again mut&.wait_for(s, 10_000_000) == null);
    _ = again mut&.cancel(s);

    // cancelling a task that never ends on its own
    count: atomic.Value(u32) = .{ .raw = 0 };
    t := try s.concur(ticker, (s, count mut&));
    while count&.load(.acquire) < 3 { _ = s.sleep(1_000_000) }
    try expect(t mut&.cancel(s) >= 3);

    // many tasks, waited for together
    total: atomic.Value(u64) = .{ .raw = 0 };
    g: std.stream.Group = .{ };
    for i: u64 in 1..=100 { g mut&.async(s, add, (total mut&, i)) }
    g mut&.wait(s);
    try expect(total&.load(.acquire) == 5050);
    return .ok;
};
```

## What a cancel does

A cancel is a request, and the same code meets it the same way under
every stream:

- **Where it is seen.** `fut mut&.cancel(s)` sets a flag; the task sees
  it at its next wait: `s.sleep`, `s.wait_while`, a network receive,
  send or accept that waits for the socket, a read of a pipe or terminal.
  Those return `.canceled`. Code that doesn't wait (a computation, a
  regular file's read, a blocking C call) runs on; a long loop checks
  `s.canceled()` itself.
- **What an operation did.** A canceled operation either did nothing
  (`.canceled`) or finished (its count, which may be short, as any read's
  may). Bytes received before the cancel are in the buffer and the count
  says how many, so a read loop handles `.canceled` the way it handles
  the end of the input, with what it already has.
- **Cleanup.** The task stops by returning, through its own `defer`s,
  as on any error. `cancel` (like `await`) returns only after the task
  has finished, so its `defer`s have run, and buffers and locals the task
  was given by pointer are free to reuse once `cancel` returns, not
  before. `Group.cancel` waits for every task of the group.
- **Each stream.** With `Stream.blocking()`, `async` ran the task to the
  end already, so `cancel` only takes its result. `Threaded` waits in
  steps of at most 10 ms and sees a cancel within one. `Evented` cancels
  the operation in the kernel (io_uring's cancel, `CancelIoEx` on
  Windows).
- **No room.** `async` never fails: where there is no thread or stack for
  another task, it runs the task in place, as `blocking()` does.
  `concur` fails instead, with `.unavailable` or `.system_resources`.

## A server

Network code is where the event loop shines. This echo server accepts
connections and answers each one in its own task; on `Evented` that's
one thread and a small stack per connection:

```nox
std := import("std.nox");
using std.prelude;
using std.testing;
Stream := std.Stream;
net := std.net;

// Sends back whatever one client sends, until it hangs up.
serve := proc(s: Stream, c: net.Connection) -> Result(Error) {
    defer c.close(s);
    buf: [256]u8;
    while true {
        n := try c.read(s, buf mut&[..]);
        if n == 0 { break }
        try c.write_all(s, buf&[0..n]);
    }
    return .ok;
};

// Accepts `n` clients, each served in a task of its own.
accept_loop := proc(s: Stream, server: net.Server, n: usize) -> Result(Error) {
    g: std.stream.Group = .{ };
    defer g mut&.wait(s);
    for _ in 0..n {
        c := try server.accept(s);
        try g mut&.concur(s, serve, (s, c));
    }
    return .ok;
};

ask := proc(s: Stream, to: net.Address, text: *str) -> Result(Error, bool) {
    c := try net.connect(s, to);
    defer c.close(s);
    try c.write_all(s, text);
    got: [64]u8;
    n: usize = 0;
    while n < text.len { n += try c.read(s, got mut&[n..]) }
    return got&[0..n].eq(text);
};

test_echo := proc() -> Result(Error) {
    loop := std.stream.Evented.new(std.testing.allocator);
    defer loop mut&.drop();
    s := loop mut&.stream();
    server := try net.listen(s, net.Address.localhost(0), .{ });   // port 0: any free one
    defer server.close(s);
    acceptor := try s.concur(accept_loop, (s, server, usize.from(2)));
    a := s.async(ask, (s, server.address, "hello"&));
    b := s.async(ask, (s, server.address, "fibers"&));
    try expect(try a mut&.await(s) and try b mut&.await(s));
    try acceptor mut&.await(s);
    return .ok;
};
```

Nothing in `serve`, `accept_loop` or `ask` mentions fibers, threads or an
event loop. Swap `Evented` for `Threaded` and the same test runs with a
thread per task; swap it for `Stream.blocking()` and `concur` reports
`.unavailable`, because a blocking stream really can't accept and talk
at the same time.

## Choosing a stream

| Stream | Runs tasks | Good for |
|---|---|---|
| `Stream.blocking()` | right away, one after another | scripts, tools, tests, anything sequential |
| `stream.Threaded` | on a pool of OS threads (one per CPU), more when `concur` needs them | CPU-heavy tasks, blocking libraries, connecting to many other machines |
| `stream.Evented` | in one thread, each on a fiber, switching when it waits | a server's connections, mostly waiting |

A task on `Evented` runs alone until it waits: a long computation in one
fiber holds up all the others. Put such work on a `Threaded` stream, or
on a thread of its own. Looking up a host's name and connecting to it
(`net.connect`, `http.Client`) hold up the loop too, for now: a program
that connects to many machines, some of them dead, wants `Threaded`.

Work that only computes needs no `Stream`: `std.jobs` cuts a loop into
jobs for every core. [What to use for what](../learn/what-to-use.md) has an
example of each, and what they cost.

## Blocking calls

Without async functions, the colours come back in a milder form: a call
that waits *without* the Stream (C's `sleep`, a `read` on a pipe,
`Thread.join`, `Condition.wait`) works with `Stream.blocking()` and
`Threaded`, but on `Evented` it stops the whole loop, every task with it.
The compiler warns about those calls in any procedure that takes a
`Stream`, following the calls it makes (into the library too) down to the
C function that waits:

```text
warning: 'nap' blocks the thread in 'serve', which takes a Stream (nap -> sleep)
```

It also warns about a lock (`thread.Mutex`, `atomic.SpinLock`) still held
where the procedure waits through its Stream: on `Evented`, another task
taking it would block the thread for good, since the task holding it
never gets to run again. A lock taken and given back between two waits is
fine, and so is a clock read (`s.now`). Last, `Stream.blocking()` inside
such a procedure is a warning too: use the Stream it was given.

The fix is always to wait through the Stream: `s.sleep(ns)`, `std.fs`,
`std.net` and `std.process` with `s`, futures instead of threads. Calls
through procedure pointers aren't followed, and neither are procedures
that take a Stream themselves: those are checked on their own.

## Exercises

1. Write `parallel_sum(s, xs: *[]u64) -> u64` that splits `xs` in four
   parts summed with `s.async`. Time it with the three streams on ten
   million numbers.
2. Make the echo server close a client that stays silent for one second
   (`wait_for` on the read, or a sleep in a `select`).
3. Write a `timeout(s, ms, f, args)` helper on top of `select`. What
   happens to the task that loses?
