# Guide to the standard library

What `import("std.nox")` provides, subject by subject, and why it is the
way it is. [The library, name by name](https://neperion.github.io/noxlang/std/index.html) has an entry for each
procedure and type, made from the comments in `lib/`. The language itself
is in the [language reference](language.md); the [tour](../learn/tour.md)
shows the library at work in its last chapters.

## Layout

`lib/std.nox` gathers the namespaces, one file each in `lib/std/` (a
large one keeps its parts in a folder of its name, as `io` its readers
and writers in `lib/std/io/`), and
holds the core: `panic`, `assert`, `unreachable`, `exit`, `Error`,
`Result(E, T = ())`, `Format` (the type of runtime f-strings, from
`builtin`), `ParseIntError` and `ParseFloatError`, and `u.tag_name()`
(the name of a union value's active variant). `panic` takes a `Format`,
so its message can be an f-string: `panic(f"index {i} out of {n}")`.
A panic while one is being printed (the printing itself failed) stops the
program at once with `panic: another panic while printing one`, so `panic`
never calls itself (Zig and Rust do the same).

A program changes parts of std in one `std.Options` value, `options`,
that its root file declares and exports (std reads it through
`import("root")`; Zig's `std_options`):

```nox
export { options }
options := std.Options{ .panic = report& };
```

`.panic`, a `proc(message: Format, location: *str) -> Never`, is what
`panic` and every failed check call (default: `std.default_panic`, which
prints `panic: ...` and exits with code 134, or without an OS prints to
the console and traps); `.console`, a `proc(bytes: *[]u8)`, is where
printing goes on a target without an OS (tooling.md, "Without an OS");
`.interrupts` names the handlers of the CPU's exceptions where std builds
their table (`.{ .SysTick = tick& }` on a Cortex-M, same page);
`.memory` says where flash and RAM are, for the linker script the build
writes (default: the chip package's); `.checks = .trap` makes a failed
check in `debug` and `safe` builds stop at once, with no message and no
location in the program (default `.message`: through `.panic`). A field
left out keeps the target's default. `std.panic_cleanup`, a `?*proc()`,
runs once before `default_panic` prints (`term.Terminal.open` sets it, so
that a panic gives the terminal back first).

Some of the library is methods rather than procedures: a module's `with
T: type` blocks give methods to the types they apply to, and they exist
once the module is imported (std imports all of its modules), so they
need no namespace: `x.hash()`, `name.eq("nox"&)`, `i32.parse(text)`,
`u32.read(bytes, .little)`, `f"{n} items".allocate(a)`.

Everything is written in Nox. On Linux, files, directories, processes,
sockets, clocks and memory mappings are the kernel's own system calls
(`std/os/linux.nox`, on its `syscall`, inline assembly). A program for
Linux on x86-64 or AArch64 that uses no C has no C library in it at all: std
keeps the environment, makes the threads and ends the program itself
(`std/os/linux_process.nox`), and looks host names up with its own resolver
(`os.resolver`). For WebAssembly's WASI, too, such a program calls the
system directly (`std/os/wasi.nox`). Elsewhere, and in a program that uses
C, std goes through the C library for these, which only `std/libc.nox` and,
for macOS, `std/os/darwin.nox`
declare (used by `std/os.nox` and a few low-level places). On a target
without an OS its names are compile errors that say so, so what doesn't
reach them (numbers to text and back, allocators on a buffer, containers)
works there unchanged.

Conventions, after Zig: whatever allocates takes an `Allocator` argument
(containers don't store one), and procedures that can fail return a
`Result` with a precise error type. Names: `T.new(...)` builds a value
from its parts and `T.from(...)` from a value of another type (where a
literal `.{ }` isn't enough; either may allocate); `x mut&.drop(...)`
frees what it holds. There is no `init` or `deinit`.

## The prelude and errors

Errors follow Rust: an error is any type, usually a union of the ways
something can fail (`ParseError := union { alloc: AllocError, empty: }`),
and `try` converts errors into a union that has a variant holding them.

- `prelude`: the everyday names, for `using std.prelude;`: `print`,
  `println`, `eprint`, `eprintln` (also `std.eprint`, `std.eprintln`), `panic`, `assert`, `unreachable`, `Error`, `Result`,
  `Format`, `Formatter`, `Allocator`, `AllocError`, `List`, `String`, `HashMap`,
  `HashSet`. Tests usually add
  `using std.testing;`.
- **`Error`**: the error of everyday code, a union holding any error of
  the library as it is: `alloc`, `os`, `read`, `write`, `parse_int`,
  `json`, `http`, `authentication` and so on (`lib/std.nox` lists them).
  It holds no text and allocates nothing (12 bytes). `try` puts an
  error into the variant holding its type, and a union error whose
  variants all exist in the target (by name and type, like
  `io.ReadAllocError { read, alloc }`) variant by variant, so in a
  procedure returning `Result(Error, T)`, `try` works on every library
  call. Your own failures go in a union of your own, which can hold
  `Error` as a variant (`ConfigError := union { std: Error, missing_level: }`).
  Every error union of the library, and `Error`, has `e.describe()`: what
  it means in a few words (a `*str` of static text; payloads such as
  positions are left to the caller).

## Collections

Iterators are structs with a `next` method returning an optional, used
with a binding: `with it := map&.iterator() while it mut&.next()? => e: { }`.

- `List(T)`: a growable array: `elems` (a slice) and `capacity`;
  `List(T).from(a, elems)` (a copy), `append`, `extend` (a slice),
  `append_n`, `insert`, `pop`, `remove` (keeping the order),
  `swap_remove`, `resize`, `truncate`, `clear`, `last`, `reserve(a, n)`
  (room for `n` more), `to_owned_slice`, `clone`, `drop`.
- `HashMap(K, V)`: open addressing (linear probing; each slot keeps 7
  bits of its key's hash, so a lookup compares only the keys whose bits
  match); keys are hashed and compared through
  their types (`key.hash()`, `hash.equal`), so strings compare by
  contents and structs field by field: `put`, `get`, `get_ptr`,
  `get_or_put`, `contains`, `remove`, `count`, `iterator()` (entries with
  `key` and `value` pointers), `clear`, `clone`, `drop`.
- `HashSet(T)`: a `HashMap(T, ())`: `insert` (true if it was new),
  `contains`, `get` (the stored value equal to it), `remove`, `count`,
  `iterator()` (pointers to the values), `clear`, `clone`, `drop`. Two
  sets: `add_all(a, other)` (then it holds what either held),
  `keep_only(other)` (what both held), `remove_all(other)`,
  `contains_all(other)`, `intersects(other)` (whether they share a value).
- `SortedMap(K, V)`: a table in the order of its keys, a B-tree. The calls
  of `HashMap`, and `first`, `last`, `at_or_after(key)`,
  `at_or_before(key)` (an entry: `key` and `value` pointers, or null),
  `iterator()` (from the lowest key up), `iterator_from(key)`,
  `pop_first` and `pop` (the last) take an entry out. Keys are compared with
  `<`, or their `order` method (texts, by their bytes); a NaN comes after
  all numbers. Finding
  a key among ten takes as long as in a `HashMap`, among a hundred twice as
  long, among a million nine times: it is for tables whose order is asked
  for. Entries move when others come and go, so an entry's pointers hold
  until the next change.
- `SortedSet(T)`: a `SortedMap(T, ())`, with the calls of `HashSet` and
  `first`, `last`, `at_or_after`, `at_or_before`, `iterator_from`,
  `pop_first`, `pop`.
- `BitSet`: a set of numbers from 0 on, one bit each: the calls of
  `SortedSet` but `pop_first`, `pop` and `get` (numbers come by value, not
  as pointers), `first_missing()` (the lowest number not in it),
  `reserve(a, n)` (room for the numbers below `n`). Its memory goes up to the
  highest number: 125 KB for a million.
- `Queue(T)`: items that wait their turn, in a ring, quick at both ends:
  `append`, `pop_first` (the one that waited longest), `prepend`, `pop`
  (the last), `first`, `last`, `at(i)` (a pointer), `iterator()`
  (pointers), `len()`, `reserve`, `clear`, `drop`.
- `PriorityQueue(P, T)`: items that come out by their priority, the lowest
  first: `add(a, priority, item)`, `first` and `pop_first` (a struct of
  `priority` and `item`), `len()`, `clear`, `drop`. Priorities are compared
  with `<`, or their `order` method (texts).
- `sort`: `sort` (by `<`, or `a.order(b)` for types without `<`, so
  text and bytes too; numbers many at a time on processors with AVX2 or
  AVX-512; -0 before 0, and floats that are no number, NaN, at the end, for
  all of these), `sort_by(items, less_than)` (introsort, not
  stable, no allocation), `stable_sort(a, items)` (integers need no room) and
  `stable_sort_by(a, items, less_than)` (merge sort, `O(n log n)`, equal
  items keep their order; it needs `n / 2` items of room, from `a`),
  `insertion_sort_by` (stable, for short slices), `is_sorted`,
  `binary_search`; `before(x, y)`, the order `sort` goes by, for a
  `less_than` of your own (`return sort.before(x.name, y.name);`).
- `hash`: `x.hash()` (a method of every type that `T.is.hashable()`:
  any value, through its type), `equal(a, b)` (`==` with slices compared
  by contents), `bytes` (as wyhash hashes them: not the same across
  Nox versions), `mix`. `sha256(bytes)` (a `[32]u8`, the same on
  every machine; `Sha256` to hash in pieces: `update`, `final`; made with
  the processor's SHA instructions where it has them) and `hex(digest)`
  (64 lowercase digits).

## Text

- `String`: growable text, built as `List` is: `text` (a `*mut str`,
  what it holds) and `capacity`. There is no implicit `*String` to
  `*str`: read it through `s.text` (`s.text.starts_with("#"&)`,
  `f"{s.text}"`). `from(a, text)`, `from_utf8(a, bytes)` (bytes from
  outside, checked: a `FromUtf8Error` if they aren't UTF-8), `len()`
  (bytes), `count_chars()`, `append`, `print(a, f)` (an f-string,
  formatted in place), `append_char(a, c)`, `insert`, `remove_range`, `pop`
  (the last `char`),
  `truncate` (between code points), `clear`, `reserve`, `replace`,
  `chars()` (an iterator of `char`s), `to_upper_ascii`,
  `to_lower_ascii`, `clone`, `to_owned_str` (a `*mut str` to free with
  `a.free(text)`), `drop`. Every change keeps the text UTF-8: a position
  that isn't between code points panics, in every build.
- Text (`lib/std/str.nox`, methods of `*str` and `*mut str`): `str` is
  bytes that are valid UTF-8 (language.md, "Text and bytes"). A `*str`
  is also a read-only `*[]u8`, so the byte methods of `mem` work on it
  and give bytes (`index_of`, `eq`, `starts_with`, ...); these give
  text: `(*str).parse(bytes)` (a `Result(Utf8Error, *str)`),
  `(*str).from(bytes)` (panics on bytes that aren't UTF-8 in `debug`
  and `safe` builds; `str.from(bytes)` checks constant bytes at compile
  time), `(*mut str).parse` and `(*mut str).from` the same for text that
  may change, `part(start, end)` (a slice that panics unless both ends
  are between code points), `is_boundary(i)`, `trim(chars)`,
  `trim_start`, `trim_end` (white space when no `chars` are given),
  `split(delimiter)`, `split_once(delimiter)` (before and after the first
  one: `(name:, value:) = line.split_once("="&)? orelse continue;`),
  `strip_prefix(prefix)` and `strip_suffix(suffix)` (the rest, or null if
  it isn't there), `tokenize(chars)` (white space too: the words) and
  `lines()` (ended by `\n` or `\r\n`), iterators of `*str` whose
  `collect(a)` puts them all in new memory, `chars()` (an iterator of
  `char`s: U+FFFD for what isn't UTF-8), `to_upper_ascii`
  and `to_lower_ascii` (on a `*mut str`), `replace(a, from, to)`,
  `parts.concat(a)` and `parts.join(a, separator)` on a `*[]*str`, `a.dupe_str(text)` (a
  `*mut str` copy). `(*str).from_unchecked(bytes)` takes bytes as text
  without looking and `text.bytes_unchecked()` gives a `*mut str`'s
  bytes to write: `nox audit` lists both (safety.md, U15).
- Text and numbers (`std/parse.nox`, methods): `i32.parse(text, base =
  10)` for every integer type (base 0 reads a `0x`/`0o`/`0b` prefix; `_`
  between digits; a `ParseIntError`), `f64.parse(text)` for floats (a
  `ParseFloatError`; decimal or `0x` hexadecimal, `inf`, `nan`, rounded
  exactly to the nearest value, in Nox for every float type;
  whitespace around the number is an error), `T.parse_prefix(text)`
  (and `(text, base)` for integers) for the number at the start of a
  text, C's `strtod`/`strtol`: `?(value, bytes used)`, null when there
  is none or it doesn't fit, `c.digit_value(16)` on a `u8` or a `char`
  (null for what is no digit). Numbers to text are
  f-strings, and f-strings to text are methods of `Format`
  (`std/io/reader_writer.nox`): `f.allocate(a)` (new memory),
  `f.write_to(buf)` (the start of `buf`, or `.no_space`), `f.len()` (the
  length only). Floats are written in the shortest text that reads back
  as the same value, with a precision (`{x#.2}`, `{x#.3e}`) rounded
  exactly, `{x#a}` in hexadecimal (C's `%a`, always `0x1.` and the bits
  after it, an `f80` too), all in Nox for every float type (`f80` and
  `f128` with big integers, about 10 KB of stack). An `f16` is written
  in its own shortest text (`0.1`; its largest, 65504, as `65500.0`).
- Your own types' text: a method returning `Format.from(self, write&)`,
  where `write` is a `proc(value: *T, out: *mut Formatter)` writing with
  `out.write(bytes)` and `out.print(f"...")`. Nothing calls it for you:
  `f"{p&.fmt()}"` asks for it, and `f"{p}"` prints the fields as for any
  struct. The procedure runs when the receiving procedure formats the
  text, as an f-string's formatting does.
- `StringPool`: one copy of each string (`intern(a, text)` gives the
  pool's copy, so two interned strings are equal when their pointers
  are), and a small number for each (`intern_id`, `id(text)`,
  `string(id)`), `get`, `count`, `drop(a)`. The copies are kept in blocks
  of 4 KiB, so interning allocates rarely.
- Characters (language.md, "Characters"): `text.chars()`,
  `c.digit_value(10)`, `c.ascii()` (its byte for `ascii`'s procedures, null
  when it isn't ASCII), and `unicode`, which takes and gives `char`s.
- `unicode`: `utf8_encode(c, out)` (how many bytes it wrote), `utf8_decode`
  (a `Decoded`: `char`, `len`), `utf8_len(c)`, `utf8_validate`,
  `utf8_count`, `code_points(bytes)` (an iterator of `char`s, `chars()` for
  bytes that may not be UTF-8: invalid ones give U+FFFD), `Utf8Error`. Grapheme clusters (UAX #29): `graphemes(text)`
  (an iterator of `*[]u8`), `grapheme_end(text, start)`. Where a line
  may be broken (UAX #14, its default rules): `line_breaks(text)`, an
  iterator of `LineBreak` (`at`, the byte the next line starts at, after
  the spaces; `must`, after a line break and at the text's end). It
  allocates nothing. Scripts written without spaces whose words only a
  dictionary knows (Thai, Khmer, Lao, Burmese) break at spaces alone.
  Terminal columns: `width(c)` (0, 1 or 2; East Asian ambiguous counts 1),
  `grapheme_width(cluster)` (an emoji with U+FE0F and a flag take 2) and
  `text_width(text)` (by cluster; controls and tab take 0).
  `next_case(c)`: the next character that is the same letter in another
  case, by simple case folding (`k`, `K`, the Kelvin sign `K`, then `k`
  again; `c` itself when it has none). `VERSION`: the Unicode version of
  the tables (18.0.0, from tools/gen_unicode.nox).
- `ascii`: byte classes (`is_digit`, `is_hex_digit`, `is_alpha`,
  `is_alnum`, `is_ident_start`, `is_ident`, `is_space`, `is_upper`,
  `is_lower`, `is_print`, `is_control`), `to_upper`, `to_lower`,
  `eq_ignore_case`, `order_ignore_case` (an `Order`, C's
  `strcasecmp`), `starts_with_ignore_case`, `index_of_ignore_case`,
  `lower_in_place`, `upper_in_place`, and `Scanner`
  (`.{ .text = t }`, for small parsers in place of regular expressions):
  `peek`, `peek_at(n)`, `next`, `at_end`, `eat(c)`, `eat_str(s)`,
  `take_while(pred)`, `take_until(c)`, `skip_spaces`, `take_number(T)`
  (`T.parse_prefix`), `rest`.
- `regex`: regular expressions in RE2's syntax, matched in time linear
  in the text (no back references or look-around), over UTF-8 one code
  point at a time; groups as RE2 and Go's regexp give them.
  `compile(a, pattern)` gives a `Regex` or a `SyntaxError` (`problem`, a
  `Problem` such as `.missing_paren`, and `at`, the byte; `describe()`);
  `must(a, pattern)` panics instead, so a pattern in a top-level
  constant is compiled while building, a mistake in it is a build error
  and the program starts with the compiled pattern as data. Matching
  takes an allocator for its work memory: `is_match(a, text)`,
  `find(a, text)` (a `?Span`, bytes `start..end`), `find_at(a, text,
  start)`, `captures(a, text, groups)` (fills a `*mut []?Span`: the whole
  match, then each group), `find_all(a, text)` (new memory),
  `matches(a, text)` (an iterator with each match's groups: `next()`,
  `group(k)`, `drop(a)`) and `replace_all(a, text, template)` (`$1`,
  `${name}`, `$0`, `$$`). `group(name)` gives a named group's number;
  `drop(a)` frees a pattern compiled at run time. `(?i)` uses Unicode's
  simple case folding; `\d \w \s \b` are ASCII.

## Input, output and waiting

- `io`: input and output, after Zig's IO interfaces.
  - Readers and writers: A `Writer` (buffer, `end`, a vtable with
    `drain`) and a `Reader` (buffer, `seek`, `end`, a vtable with `read`)
    are plain structs, so code taking a `*mut Writer` writes anywhere.
    `Writer`: `write`, `write_all`, `write_byte`, `write_byte_n`,
    `write_int(value, endian)`, `print`
    (a value as in an f-string: `w.print(f"{x}\n")`, formatted straight
    into the buffer), `write_format(f)`, `flush`, `buffered`;
    `Writer.fixed(slice)`, `Writer.discarding()`, and `Allocating` (into
    memory that grows: `written`, `to_owned_slice`, `to_string`). `Reader`:
    `read`, `read_exact`, `peek`, `take`, `take_byte`, `peek_byte`,
    `take_int(T, endian)`, `discard`, `take_delimiter(byte)`, `take_line`,
    `read_line(a)` (a line of any length, in new memory), `read_to_end(a)`,
    `stream_to(writer)`; `Reader.fixed(bytes)`. Errors:
    `WriteError` (`no_space`, `failed: os.Error`), `ReadError`
    (`end_of_stream`, `too_long`, `failed`).
    `Error` is either failure (`read` or `write`), for `stream_to`.
  - The process's own: `stdin`, `stdout`, `stderr` (files), and `print`, `println`,
    `eprint`, `eprintln`, which write one value, formatted as in an
    f-string (print several with an f-string). `print` and `println` go
    through a buffer, sent at the end of each call when stdout is a
    terminal, else when full, at exit, on a panic and on `io.flush()`
    (call it before writing to `io.stdout` yourself); threads can print at
    once, each call's text staying whole. `eprint` and `eprintln` format
    into a 1 KiB buffer on the stack and send it at the end of the call,
    so a message that fits goes out in one write (whole, even with
    several threads writing) and nothing waits in a buffer.
    Reading what the user types: `read_line(a)` (the next line of stdin,
    without its `\n` or `\r\n`, in new memory; null when the input has
    ended) and `prompt(a, question)` (prints the question first); both read
    through one buffered reader, `input()`, which is the one to use for
    stdin when mixing them with other reads.
- `Stream` (std/stream.nox, after Zig 0.16's `Io`): how a program waits.
  Everything that waits takes one (files, directories, processes, the
  network, sleeping, clocks); `print` and `read_line` don't.
  `Stream.blocking()` runs everything in the calling thread;
  `stream.Threaded.new(a)` (then `pool mut&.stream()`, and
  `pool mut&.drop()` at the end) runs tasks on a pool of OS threads, one
  per CPU (a task runs in place when they are all busy; `concur` gives it
  a thread of its own); `stream.Evented.new(a)` runs them all in the
  calling thread, each on a stack of its own (a fiber), switching when
  one waits for a socket, a pipe, a timer or another task, and sleeping
  until the OS says one can go on: io_uring on Linux 5.11 and later (reads,
  regular files' too, receives and accepts go to the kernel's completion
  queue), an I/O completion port for sockets on Windows (pipes looked at
  every few milliseconds), kqueue on macOS and FreeBSD (regular files
  read in place), `poll` elsewhere or with
  `stream.Evented.new(a, .{ .completions = false })`; `loop&.backend()`
  says which (`.io_uring`, `.iocp`, `.kqueue`, `.poll`). Fibers are `ucontext` on
  POSIX, Win32 fibers on Windows. Each fiber's stack is what its task can
  use at most, as `nox stack` counts it (`builtin.stack_need`), plus
  64 KiB for the C library's frames, or 256 KiB where that isn't known
  (recursion); no API sets it. It sits above a guard page (mapped,
  so only the pages it touches use memory): an overflow is a crash,
  reported as "stack overflow" in checked builds, never a silent write
  past the end. A fiber whose task has finished keeps its stack for the
  next task (up to 1,024 of them, freed by `drop`), so starting a task
  usually costs no system call. Linux lets a process map about 32,000
  such stacks at once (`vm.max_map_count`: a stack and its guard page
  take two of its 65,530 mappings). The same code runs on all three. `s.async(f, (args...))` starts `f`, maybe at the same time as
  what follows (with `blocking()` it just runs then, and so it does
  wherever the system has no room for another thread or stack), and gives a
  `Future(R)`; `s.concur(f, args)` must run at the same time (`.unavailable`
  otherwise, `.system_resources` when there is no room); `fut mut&.await(s)` waits for the result,
  `fut&.is_done(s)` asks, `fut mut&.wait_for(s, ns)` waits at most `ns`
  (null if it isn't done: a timeout), `fut mut&.cancel(s)`
  asks the task to stop first (its `s.sleep` returns `.canceled` and
  `s.canceled()` becomes true; with `Threaded` and `Evented`, a network
  read or accept, or a read of a pipe, it is waiting in returns
  `.canceled` too). `s.select((a mut&, b mut&))` waits for the first of
  several futures and gives its index (await or cancel each afterwards). `Group` starts tasks
  together and waits for them together (`g mut&.async(s, f, args)`,
  `g mut&.concur`, `g mut&.wait(s)`, `g mut&.cancel(s)`). `s.sleep(ns)`, `s.now(.real)` and
  `s.now(.monotonic)` (nanoseconds). `s.wait_while(word, expected, ns)`
  waits while an `atomic.Value(u32)` holds `expected`, until whoever
  changes it calls `s.wake(word, count)` (another task, a thread, or the
  host's code on a page), or `ns` passes (null: no limit); it may return
  early, so it is called in a loop that checks the word (Zig's
  `futexWait`/`futexWake`): a futex on 64-bit Linux, `WaitOnAddress` on
  Windows, a parked fiber with `Evented` (another thread's change is seen
  within a millisecond), short sleeps elsewhere, and on wasm32-freestanding
  a suspension of the program through JSPI (tooling.md, "WebAssembly
  without WASI"). On Windows the blocking Stream's clocks and sleep are
  Windows's own (`QueryPerformanceCounter`, `GetSystemTimePreciseAsFileTime`,
  a high-resolution waitable timer), so it needs Windows 8 or later. A Stream
  is a context and a `VTable`
  whose fields all have defaults (the OS's blocking calls), so another
  implementation sets only what it changes. `ConcurError` and `Canceled`
  are in `std.Error`.
- `fs`: through a Stream. Paths are bytes (`*[]u8`: a `*str` passes as
  one), as the OS keeps them; so are the names and paths it gives back.
  `File` (`open(s, path, options)`,
  `create(s, path)`, `close(s)`, `read(s, buffer)`, `write_all(s, bytes)`,
  `seek_to`, `seek_by`, `position`, `size`, `is_terminal`,
  `map(s)`: the whole file mapped read-only into memory, a `Mapped`
  (`bytes`, valid until `unmap()`, even after `close`; pages are read as
  they are touched; another program that shortens the file meanwhile
  makes a read past its end stop the program; `.unsupported` on WASI),
  `wait_readable(s, ns)` (true once a read won't wait: a terminal, a
  pipe; false when `ns` passes first, null: no limit; `ppoll` or `poll`,
  a console or pipe wait on Windows, a parked fiber on `Evented`);
  `writer(s, buffer)` gives a `File.Writer`, written through
  `fw.writer mut&`, and `reader(s, buffer)` a `File.Reader`
  (`fr.reader mut&`), which must stay in place while used);
  `read_file(s, a, path)`, `write_file(s, path, bytes)`,
  `append_file(s, path, bytes)` (at its end), `delete_file`,
  `delete_dir`, `make_dir`, `make_dirs(s, path)` (with the folders above
  it; one that is there is fine), `rename`, `copy_file(s, from, to)` (a
  program stays one; Linux does it by itself, and macOS for a new file: in
  no time where the file system lets both files share their bytes), `copy_tree(s, a, from, to)` (a folder with all it
  holds, into one that may be there), `stat` (a `Stat`: `kind`, `size`),
  `exists`; `Dir.open(s, path)` then `d mut&.next(s)` (an `Entry`: `name`,
  `kind`: `.file`, `.directory`, `.sym_link`, `.other`, `.unknown`) and
  `close(s)`; `walk(s, a, root)`, a `Walker` giving every entry below,
  depth first (`path`, `name`, `kind`, `depth`; `w mut&.skip(s)` right
  after a directory leaves out what it holds; an error of `next` is about
  one folder, `w&.current()`, and the next call goes on after it),
  `drop(s)` at the end;
  `delete_tree(s, a, path)` (a directory and everything in it, never
  following symbolic links). Temporary files: `temp_dir()` (`TMPDIR`, or
  `TEMP` on Windows, else `/tmp`), `TempDir.create(s, a, prefix)` (a new directory with
  a random name: `path`, `join(a, name)`, and `drop(s, a)`, which deletes
  it with its contents) and `TempFile.create(s, a, prefix)` (`file` open
  for writing, `path`, `drop(s, a)` closes and deletes it).
- `path`: paths, nothing touching the disk (the parts of a `*str` are
  `*str`, those of a `*[]u8` bytes): `join(a, parts)`,
  `basename`, `parent` (null at the top), `extension` (with its dot),
  `stem`, `is_absolute`, `separator`, `is_separator` (`/`, and `\` too on
  Windows).
- `process`: through a Stream. `run(s, a, argv, options)` runs a program
  to its end and gives a `RunResult` (`term`, `stdout`, `stderr`, read at
  once: stderr in a task of `s` (`s.concur`), or on a thread of its own
  where `s` runs no tasks; `drop(a)`); `Child.spawn(s, a, argv, options)`
  (`SpawnOptions`: `stdin`, `stdout`, `stderr` each `.inherit`, `.pipe`
  or `.ignore`, `cwd`, `env`, `group`, and `pass_fds`, descriptors kept
  open in the child at their numbers, on POSIX) gives a `Child` whose piped streams are
  `File`s, `close_stdin(s)`, `wait(s)` (a `Term`: `.exited(code)`,
  `.signal(n)`). `RunOptions.stdin` gives `run` the program's input
  (written by another task or thread in the same way, so a program
  reading and writing a lot doesn't block). `find_program(s, a, name)` looks for a program on the
  `PATH` (also with `.exe`, `.cmd` or `.bat` on Windows), null if it isn't there. `args`,
  `exit`.
- `net`: TCP through a Stream, IPv4 and IPv6. `Address` (`ipv4(...)`,
  `localhost(port)`, `any(port)`, `parse(text, port)`), `resolve(s, a,
  host, port)`, `connect(s, address)`, `connect_host(s, a, host, port)`
  (the first address that answers), a `Connection` (`read`, `write_all`,
  `writer(s, buffer)` and `reader(s, buffer)` as for files, `close`);
  `listen(s, address, options)` gives a `Server` (`address`, with the
  port the OS picked for port 0; `accept(s)`, `close`); UDP with
  `udp_bind(s, address, options)` (`UdpOptions`: `.broadcast = true` to
  send to 255.255.255.255 or a subnet's broadcast address), a `UdpSocket` (`send_to(s, bytes, to)`,
  `receive_from(s, buffer)`, a `Received`: `len`, `from`). Errors are
  `os.Error`, which has the network's (`connection_refused`,
  `address_in_use`, `unknown_host`, ...). `net.unix`: Unix domain
  sockets (Linux, macOS, the BSDs; `.unsupported` on Windows):
  `listen(s, path)` gives a `Server` (`accept(s)`, `close`),
  `connect(s, path)` and `pair(s)` (two ends) a `Connection` (`read`,
  `write_all`, `shutdown`, `close`, and `send(s, bytes, fds)` /
  `receive(s, into, fds)`, a `Received`: `len`, `fds`, which hand over
  open files with the bytes, at most `max_fds` at once;
  `peer_process()`, the other side's process id on Linux and macOS). A
  path starting with a 0 byte is a Linux abstract name.
- `term`: the terminal a program runs in. `Terminal.open(s, a, options)`
  (`Options`: `alternate_screen` (default on), `mouse`, `mouse_moves`,
  `paste` (default on), `focus`) puts it in raw mode (each key as it is
  pressed, no echo, Ctrl+C a key) and says `.not_a_terminal` when
  standard input or output isn't one; `t mut&.close(s)` gives it back
  (a panic does too, through `std.panic_cleanup`; `term.restore()` for
  another panic handler). `t&.size()` (`cols`, `rows`); `t mut&.next(s,
  ns)` waits at most `ns` (null: no limit) for an `Event`: `.key`
  (`Key`: a `Code`, `.char = c`, `.enter`, `.tab`, `.backspace`,
  `.escape`, arrows, `.home`, `.end`, `.page_up`, `.page_down`,
  `.insert`, `.delete`, `.f = n`, and `Mods` `shift`, `alt`, `ctrl`),
  `.mouse` (`Mouse`: `kind` press, release, drag, move, scroll_up,
  scroll_down; `button`, `col`, `row` from 0, `mods`), `.paste` (the
  text, bracketed paste, a `*str`: bytes that aren't UTF-8 become U+FFFD), `.resize` (a `Size`) and `.focus` (bool); null
  when `ns` passes. A lone Escape is told from the start of a sequence by
  waiting `ESCAPE_WAIT_MS` (30) for more. Output gathers in a buffer:
  `t mut&.write(s, bytes)`, `t mut&.print(s, f"...")`, `t mut&.flush(s)`.
  Linux (termios through `ioctl`, SIGWINCH through a signalfd) and Windows
  (the console in virtual terminal mode) for now; `Parser` reads VT input
  from any bytes (`feed(a, bytes, now_ms)`, `next(a, now_ms)`). Waiting goes
  through the Stream, so on `stream.Evented` a terminal program waits on
  keys, sockets and timers at once (examples/term_events.nox).
- `signal`: signals as values read through a Stream, not handlers.
  `Signals.open([.interrupt, .terminate]&)` (a `Signal`: `.interrupt`
  Ctrl+C, `.terminate`, `.hangup`, `.quit`, `.user1`, `.user2`) turns
  their default action (ending the program) off; `sigs mut&.next(s, ns)`
  gives the next one, or null once `ns` passes (null: no limit); `sigs
  mut&.close()` turns the default back on. One open at a time (else
  `.already_exists`). Linux (x86-64, AArch64, RISC-V 64): a handler per
  signal that only writes its number to a pipe, whichever thread it
  interrupts, and calls it interrupts go on (`SA_RESTART`). Windows: the
  console's control handler (Ctrl+C `.interrupt`, Ctrl+Break `.quit`,
  closing the window `.hangup`, logging off or shutting down `.terminate`,
  where Windows ends the program a few seconds later whatever it does;
  `.user1` and `.user2` never come). Elsewhere `open` says `.unsupported`
  for now.
- `os`: the operating system under `fs` and `io`: `Error` (one set of
  names for every OS: `not_found`, `access_denied`, ...,
  `unexpected: i32`), `Handle`, `open`, `close`, `read`, `write`, `seek`,
  `args()`, `getenv(name)`, `setenv(name, value)`, `unsetenv(name)`,
  `env_vars()` (an iterator of `EnvVar{ name, value }`; arguments,
  variables and the current directory are bytes, `*[]u8`: `(*str).parse`
  gives one as text, or the error; `while
  it mut&.next()? => v: { }`), `is_terminal(handle)`, `file_ready(handle, ms)`
  (whether a read would find something, waiting at most `ms`, -1: no limit), `exit(code)`, `random_bytes(dest)` (secure
  random bytes: `getrandom` on Linux, `getentropy`, `rand_s` on Windows, the host's on
  wasm32-freestanding), `can_execute(path)`, `set_modified(path, ns)`
  (when the file last changed, as `Stat.modified` gives it: nanoseconds
  since 1970; Windows is told the whole seconds of it). For programs that talk to
  each other on one machine: `EventFd` (`new()`, `signal()` from any
  thread, `take()` the count and clear it, `handle` readable while it
  isn't 0, to wait on in a loop: an eventfd on Linux, a pipe on macOS and
  the BSDs), `map_shared(h, len, offset)` (a `Mapped` that shows what
  others write to the file) and `map_shared_mut(h, len, offset)` (a
  `MutMapped` with writable `bytes`), and `sealed_memory(bytes)` (a
  memory file nobody can change any more, Linux); the Unix socket calls
  under `net.unix` (`unix_listen`, `send_with_fds`, ...). `has_files`,
  `has_processes` and `has_sockets` say what the target's OS has
  (WASI: no processes or sockets; `-freestanding`: none of them): using
  one it lacks is a compile error, and a `Stream` answers
  `Error.unsupported`. `os.linux`: Linux's own interface, what std makes
  its calls with on Linux (x86-64, x86, AArch64, Arm, RISC-V): `SYS`
  (the target CPU's call numbers), the kernel's constants and structures
  (`O`, `Statx`, `Timespec`, `Pollfd`, `PROT`, `MAP`, ...) and a
  procedure per call (`openat`, `statx`, `getdents64`, `ppoll`, `mmap`,
  `fork`, `execve`, `wait4`, `socket`, ...) returning the kernel's
  result; `error_of(r)` is its error number (C's `errno`) or null.
  `os.resolver`: std's own resolver of host names on Linux (as Go and
  Zig have), after musl's: `Config.system(a)` reads `/etc/resolv.conf`
  (`nameserver`, up to 3, else 127.0.0.1; `search` or `domain`;
  `options ndots:N timeout:N attempts:N`) and `Config.parse(text)` text
  written that way; `lookup(a, host, port, config&)` gives the addresses
  in new memory: an address written as numbers, else the lines of the
  hosts file that name `host` (in any case), `localhost` and the names
  under it, then the DNS servers, asked over UDP for the IPv4 and IPv6
  addresses at once and over TCP again when an answer comes cut short
  (the search domains first for a name with fewer dots than `ndots`).
  With an IPv6 address among them they are sorted as RFC 6724 says,
  those with a route first; IPv4 alone keeps the order DNS round robin
  gives.

## Memory

- `mem`: the allocator interface `Allocator` (a context `ctx: usize` and a
  vtable of `alloc`, `resize`, `free`) with `alloc(T, n)`, `create(T)`,
  `free` (a read-only slice: `a.free(text)` frees a `*mut str` too),
  `destroy`, `realloc`, `dupe`, `dupe_str`; slices of items that `==`
  compares have the methods `a.eq(b)` and (with `<`) `a.order(b)`, as
  numbers do, so they are `T.is.equatable()` and `T.is.comparable()`;
  integers have `T.read(bytes, endian)`, `x.write(bytes, endian)` and
  `x.to_bytes(endian)` (a `[T.size]u8`), the byte order (`.big`,
  `.little`) known at compile time: for one found at run time, switch on
  it once. `BigEndian(T)` and `LittleEndian(T)` are integers kept as
  their bytes, for wire formats and file headers (alignment 1, not
  numbers): `BigEndian(u32).of(n)`, `x.get()`, `x mut&.set(n)`;
  `copy(dst, src)`, `set(dst, value)`, `swap(a, b)`
  (they act on two places at once), `zeroes(T)`, `empty(T)`, `as_bytes`
  (a value's bytes), `bytes_of(items)` (a slice's bytes, to read) and
  `mut_bytes_of(items)` (a writable slice's, to write), `align_forward`.
  `from_bytes(T, bytes) -> ?T` reads a value out of bytes
  from outside (a file, a packet), and `view_bytes(T, bytes) -> ?*T` sees
  them as one in place (when aligned); both give `null` unless the length
  is `T.size` and every `bool`, union tag (any value in a `union.open`),
  integer width and `NonZero`/`NonMax`/`NonNan` holds a valid value. The bytes are the value's memory as it is (the target's byte
  order: little-endian on every target Nox has). A type holding
  pointers, slices or optionals, or a union whose variants have payloads,
  is a compile error.
  - Slices have methods (a `*str` is a read-only `*[]u8`, so they work
    on text and give bytes; `str.nox`'s own give text):
    `items.reverse()` (on a `*mut []T`); and, for items that `==`
    compares, `index_of(needle)`, `last_index_of`, `index_of_scalar(value)`,
    `last_index_of_scalar`, `has(item)` (one item, texts and slices by
    what they hold: `names.has("nox"&)`), `contains(needle)` (several in a
    row), `count` (without overlaps), `replace(a, from, to)` (new memory),
    `starts_with`, `ends_with`, `trim(values)`, `trim_start`, `trim_end`,
    `strip_prefix(prefix)`, `strip_suffix(suffix)`,
    `split_once(delimiter)`, `split(delimiter)` and `tokenize(delimiters)` (iterators,
    `mem.Split(T)` and `mem.Tokens(T)`, with `collect(a)`). A slice of slices has
    `parts.concat(a)` and `parts.join(a, separator)` (new memory):
    `path.split("/"&)`, `line.trim(" \t"&)`, `names&.join(a, ", "&)`.
- `heap`: `allocator`, std's own heap and the one to use: pages from the
  system (`mmap`, `VirtualAlloc`), no C library. A request of up to
  64 KiB gets a block of the next power of two from 16 bytes, cut from
  64 KiB slabs, through a cache of each thread's own (no lock) and a
  slot per thread (a spin lock; a thread finding its slot busy moves on
  to the next); a larger one gets pages of its own, a power of two up to
  32 MiB, kept after `free` for the next of its size (32 MiB in all) and
  moved without a copy when it grows on Linux (`mremap`). Alignments up to
  a page. It is `wasm_allocator` on WebAssembly and a compile error
  without an OS. `thread_done()` hands a thread's own cache back (std's
  threads call it as they end). `c_allocator` (malloc: for programs that
  link C, and under AddressSanitizer, which checks it), `wasm_allocator` (WebAssembly's memory,
  `memory.grow`: powers of two from 16 bytes, whole 64 KiB pages above
  32 KiB),
  `FixedBufferAllocator.new(buffer)`,
  `ArenaAllocator.new(child)` (`drop` frees everything;
  `reset(.free_all)`, `reset(.retain_capacity)` or
  `reset(.{ .retain_with_limit = n })` frees everything but keeps the
  largest chunk for the next round, `capacity()`),
  `FallbackAllocator.new(first, second)` (takes from `second` what `first`
  has no memory for; `fell_back()` is how often),
  `DebugAllocator.new(child)` (panics on double or foreign frees and frees
  of the wrong size; `drop` reports leaks and returns how many, and any
  use after it panics; in debug
  and safe builds keeps freed blocks out of reuse for a while,
  `quarantine_frees` (64, 0 turns it off) and `quarantine_bytes` (1 MB),
  and panics on a write after free when it releases them; under
  `--sanitize` or Valgrind they report reads of freed memory too; options
  `.reuse = false`, never giving an address out twice before `drop`, and
  `.guard_pages = true`, each allocation on pages of its own that become
  inaccessible when freed, so any later use faults; in debug and safe
  builds with an OS, each allocation keeps the procedures that made it
  and each freed block those that freed it, so a leak shows where it was
  allocated and a double free where it was freed before and allocated,
  `.traces = false` turns that off) and
  `FailingAllocator.new(child, n)` (fails after `n` allocations;
  `testing.run_out_of_memory` tries every `n`). Call `.allocator()` on a pointer to them (`fba mut&.allocator()`).

## Threads and time

- `thread`: `Thread.spawn(a, f, (args...))` runs `f` on a new OS thread
  (POSIX threads, or Win32's), `t.join()`, `t.detach()`, `cpu_count()`;
  `Mutex` (`new`, `lock`, `try_lock`, `unlock`, `drop`) and `Condition`
  (`wait(m)`, `signal`, `broadcast`). Set both up in their final place and
  don't copy them once used. `SpawnError` is in `std.Error`. WASI and
  targets without an OS have one thread (`has_threads` is false): there
  `spawn`, `Mutex` and `Condition` are compile errors, and `cpu_count()`
  is 1.
- `atomic`: `SpinLock` (`lock`, `try_lock`, `unlock`; `.{ }` is
  unlocked; who waits for it for more than a few microseconds sleeps in
  between), `Value(T)` (`.{ .raw = v }`) with `load`, `store`, `swap`,
  `cmpxchg`, `cmpxchg_weak`, and for integers `fetch_add`, `fetch_sub`,
  `fetch_and`, `fetch_or`, `fetch_xor`, `fetch_max`, `fetch_min`; `Order`
  (`builtin.AtomicOrder`), `fence`, `spin_hint`. `testing.allocator` and
  `DebugAllocator` can be shared between threads.
- `cpu`: what the processor that runs the program can do beyond what every
  one of its kind can, for a program that is fast on a new one and still
  runs on an old one: `if cpu.has(.avx2) { sum_avx2(x) } else { sum(x) }`.
  The faster way is written with inline assembly (`builtin.assemble`).
  For ordinary code there are levels, `.common`, `.avx2` and `.avx512`: a
  procedure with a parameter of type `cpu.On(.avx2)` is compiled for that
  one, and `best()`, `on(level)`, `common` and `all()` give the proofs it
  takes ([Procedures for newer processors](language.md#procedures-for-newer-processors)).
  `Feature` has x86-64's (`.sse4_2`, `.popcnt`, `.aes`, `.sha`, `.avx`,
  `.avx2`, `.fma`, `.f16c`, `.bmi2`, `.avx512f`...) and AArch64's (`.aes`,
  `.pmull`, `.sha2`, `.crc32`, `.lse`, `.fp16`, `.dotprod`, `.sve`...); all
  can be asked anywhere, and `has` is `false` for another kind of
  processor's, for registers the system doesn't save, and where there is
  no way to ask. The processor is asked once.
- `jobs`: a job system. `jobs.Pool.start(a, .{ })` starts worker threads
  (one per CPU less one; `.threads = N`), `pool.stop()` waits for the
  queue and ends them. `pool.spawn(group mut&, f, (args...))` queues
  `f(args...)` as a job of a `jobs.Group{ }`; `pool.wait(group mut&)`
  returns when all of the group's jobs are done, running queued jobs
  meanwhile (so jobs can spawn jobs and wait for them);
  `pool.each(count, grain, f, args)` cuts `0..count` into parts of `grain`
  items, `f(start, end, args)`, and waits for them (`args` is one
  parameter: a slice, a struct, a tuple). `each` takes no memory
  and hands out a part in a few nanoseconds; the allocator holds the
  arguments of each job spawned and must be safe across threads. A worker
  with nothing to do looks for more for some 50 microseconds before it
  sleeps, so that one short loop after another keeps its workers: loops of
  50 microseconds are worth sharing. Without threads
  (wasm32, freestanding) the pool has no workers and `spawn` runs the job
  at once.
- `time`: through a Stream: `timestamp(s)`, `milli_timestamp(s)`,
  `nano_timestamp(s)` (the wall clock), `sleep(s, ns)`, `Timer` (`start(s)`,
  `read(s)`, `lap(s)`, on the monotonic clock), `ns_per_ms` and friends.
  Dates, proleptic Gregorian: `Date` (`year`, `month`, `day`; `from_days`,
  `days` since 1970-01-01, `weekday` (a `Weekday`), `day_of_year`,
  `is_valid`, `fmt`, `parse`), `is_leap_year`, `days_in_month`;
  `DateTime` (a `date`, `hour`, `minute`, `second`, `nanosecond` and an
  `offset` in seconds east of UTC): `from_unix(ns, offset)`,
  `from_unix_seconds`, `unix()` (nanoseconds, years 1677 to 2262),
  `unix_seconds()` (any year), and RFC 3339 text: `fmt()`
  (`2026-12-13T14:30:00.25+01:00`, `Z` at offset 0) and `parse(text)`
  (`t` or a space for the `T`, a leap second's `:60`). Time zones: `Zone`
  (`time.Zone.load(s, a, "Europe/Berlin"&)` from the system's IANA
  database, `TZDIR` first; `Zone.local(s, a)`: `TZ`, /etc/localtime, or
  Windows's own setting; `Zone.from_rule(a, "CET-1CEST,M3.5.0,M10.5.0/3"&)`,
  `Zone.from_tzif(a, bytes)`, `Zone.utc()`, `drop(a)`):
  `z&.offset_at(unix_seconds)` gives an `Offset` (`seconds`, `dst`,
  `abbreviation`), `z&.date_time(ns)` the moment there, and `z&.at(local)`
  the offset a local time has (a repeated hour: the first; a skipped one:
  read with the offset before, so it lands after the change). Windows
  keeps no IANA database: `load` reads one only from `TZDIR` there.
  Errors: `time.Error` (`syntax: u32`, the byte where the text stops being
  RFC 3339; `out_of_range`; `bad_zone_data`), in `std.Error`.

## Numbers

- `math`: on `f16`, `f32` or `f64`, giving the same type (an untyped
  literal is an `f64`; an integer is an error), `sqrt` (`builtin.sqrt`),
  `inverse_sqrt`, `cbrt`, `sin`, `cos`, `tan`, `asin`, `acos`, `atan`,
  `atan2`, `sinh`, `cosh`, `tanh`, `exp`, `exp2`, `log`, `log2`, `log10`,
  `pow`, `fabs`, `floor`, `ceil`, `trunc` (towards zero), `fract`
  (`x - floor(x)`), `round` (halves away from zero), `round_even` (halves
  to even, C's `rint`), `hypot`, `fma(x, y, z)` (`x * y + z`, rounded
  once). `fma` and those that round are the processor's instruction where
  `builtin.has_fma()` and `builtin.has_rounding()`. The rest is Nox code
  ported from musl 1.2.6 (an `f32` is computed in `f64` and rounded once) (`lib/std/math/`, its licence in `LICENSE-musl`
  there), which gives musl's results bit for bit on every processor, about
  as fast as glibc's (in a kernel they are the GPU's own, which are less
  exact); `copysign(x, y)`, `is_nan`, `lerp(a, b, t)`, `step(edge, x)`,
  `smoothstep(from, to, x)`; `pi`, `e`, `tau` (as hex float literals, so
  they are exactly the nearest `f64`); of any numbers `min`, `max`,
  `clamp`, `abs`, `sign`; for
  integers up to 64 bits `pop_count`, `clz`, `ctz`, `byte_swap`,
  `bit_reverse`, `is_power_of_two`, and `div_floor`, `div_ceil`,
  `div_exact`, `modulo` (overflow-checked arithmetic is `T.checked`).
  `math.vec`: on vectors of `f32` or `f64` (`Vec(N, T)`), `dot`, `cross`
  (3 items), `length`, `length_squared`, `distance`, `normalize`, `lerp`,
  `reflect`, and item by item `floor`, `ceil`, `trunc`, `fract`, `round`,
  `round_even`, `sqrt`, `inverse_sqrt`, `exp`, `exp2`, `log`, `log2`,
  `pow`, `sin`, `cos`, `fma`, `step`, `smoothstep`; on integers too `dot`,
  `min`, `max`, `clamp`, `abs`, `sign`; small numbers side by side in a
  `u32`, as WGSL names them: `pack4x8snorm`, `pack4x8unorm`, `pack4xi8`,
  `pack4xu8`, `pack4xi8_clamp`, `pack4xu8_clamp`, `pack2x16snorm`,
  `pack2x16unorm`, `pack2x16float`, and `unpack4x8snorm` and so on;
  `Mat4(T)`, column-major as GPUs read it (`cols[c]`,
  `at(row, col)`, `row(r)`, `from_rows`): `identity`, `translation`,
  `scaling`, `rotation(axis, angle)`, `look_at` (right-handed),
  `perspective` and `orthographic` (depth 0 to 1, WebGPU and Vulkan),
  `perspective_gl` (-1 to 1), `mul`, `transform` (M·v),
  `transform_point`, `transform_direction`, `transpose`, `determinant`,
  `inverse` (null when there is none); `Quat(T)` (x, y, z, w):
  `identity`, `from_axis_angle`, `mul`, `conjugate`, `normalize`,
  `rotate`, `slerp`, `to_mat4`.
  `math.Complex(T)`: complex numbers of `f32` or `f64`, two floats side by
  side as in C and NumPy (`re`, `im`, both 0 by default): `polar(size,
  angle)`, `add`, `sub`, `mul`, `div`, `scale(k)`, `conjugate`, `abs`,
  `abs_squared`, `angle`, `exp`, `sqrt` (the root whose real part isn't
  below 0), and `z&.fmt()` for f-strings (`3.0-4.0i`). `abs`, `div`,
  `sqrt` and `exp` are right for the largest and smallest numbers too,
  also where a square on the way wouldn't fit.
  `math.big.BigInt`: integers of any size (64-bit limbs and a sign).
  Every operation returns a new value from an allocator, which you
  `drop(a)`: `from(a, n)`, `parse(a, text, base)` (base 0 reads a
  prefix), `add`, `sub`, `mul`, `div_trunc` and `div_floor` (quotient and
  remainder), `pow`, `neg`, `abs`, `shl`, `shr` (rounding down, like an
  arithmetic shift), `bit_and`, `bit_or`, `bit_xor`, `bit_not` (as two's
  complement), `order`, `eq`, `sign`, `is_zero`, `bit_len`, `to(T)` and
  `fits(T)`, `to_string(a, base)`, `clone`, and `x&.fmt()` for f-strings.
- `random`: `Random`, an interface like `Allocator` (`ctx` and a vtable
  with `fill`), with `bytes(dest)`, `next()` (64 bits), `integer(T)`,
  `below(T, n)` (in `0..n`, unbiased), `range(T, low, high)` (in
  `low..high`), `float(T)` (in [0, 1)), `boolean()`, `shuffle(items)`,
  `pick(items)`. Sources: `random.os` (the OS's secure random bytes,
  nothing to set up) and `Xoshiro256.new(seed)` (xoshiro256++, fast and
  reproducible; `.random()` gives its `Random`); `seed()` is 64 bits from
  the OS.

## Formats

- `json`: the input is bytes (`*[]u8`), and the strings in it must be
  UTF-8 (a syntax error where they stop being; a `\u` escape of half a
  surrogate pair gives U+FFFD).
  `parse_value(a, text)` (a tree of `Value`s: `.null`, `.bool`,
  `.integer` (an `i64`), `.float`, `.string`, `.array`, `.object` (its
  `Member`s in order; `v.get(key)`)), `parse(T, a, text)` (straight into
  your own type, by reflection: struct fields by name (a `char` from a
  string of one character), missing ones
  taking their default, unknown ones skipped; unions from their name or
  from `{"variant": payload}`), both a `Parsed(T)` whose `drop()` frees
  everything at once; `stringify(w, value)` and `write(w, value)` (any
  type, the same way back), compact; `write_pretty(w, value, indent)`
  puts each member and item on its own line, `indent` spaces per level.
  A piece at a time, for documents too big to hold or arriving bit by
  bit: `read(T, a, reader)` is `parse` from an `io.Reader`; a
  `Scanner.new(a, reader)` hands out `Token`s (`object_begin`,
  `object_end`, `array_begin`, `array_end`, `key`, `string`, `number` (as
  written), `bool`, `null`, `end`) with `next()` and `peek()`, reads the
  next value into a T with `read(T, a)` or passes over it with `skip()`,
  holding one string or number at a time (`max_value_len`, 4 MiB); a
  `WriteStream.new(w, indent)` writes with `begin_object`, `key`,
  `value` (any value, as `write`), `end_object`, `begin_array`,
  `end_array`, putting the commas and line breaks in (top-level values
  one per line: JSON Lines), and panics on a key outside an object or an
  unmatched end. `ParseError` (`syntax: u32`, the
  offset, `unexpected_end`, `type_mismatch`, `overflow`,
  `missing_field: u32`, the index in `T.fields`, `value_too_long`,
  `read`, ...) is in `std.Error`.
- `csv`: tables as text (RFC 4180; UTF-8, a mark before it skipped).
  `parse(T, a, text)` reads each row into a struct, the columns found by
  the names in the first row; a value can be text, a `char`, a number, a `bool`, a
  union without payloads, or an optional (null when nothing is there; so
  is a field with a default its default). It gives a `Parsed(T)`: the rows
  in `value`, all freed by `drop()`. `write(w, items)` writes them back,
  `write_row(w, values)` a row of texts. A row at a time, for tables of any
  form or size: `Scanner.new(a, reader)` and `next()` (the values of the
  next row, or null), holding one row (`max_row_len`, 4 MiB);
  `read(T, a, reader)` is `parse` from an `io.Reader`. All take `Options`:
  `.separator` (`','`) and `.header` (whether the first row has the
  names). `ParseError` gives the line (`unclosed_quote`, `after_quote`,
  `not_utf8`, `invalid_value`) or, for `missing_column`, the index in
  `T.fields`.
- `uuid`: unique ids (RFC 9562), a `Uuid` of 16 `bytes`: `v7(s)` (starts
  with the time, so later ones sort after: for rows of a database),
  `v4()` (all random), `parse(text)`, `f"{id&.fmt()}"`, `zero`. Both take a
  `Random` too, for the same ids again in a test.
- `base64`: `standard` and `url` codecs (`encode`, `decode`, with
  `_alloc` forms and `encoded_length`/`decoded_length`), RFC 4648.
  `decode` may write onto the text it reads.
- `hex`: bytes as hexadecimal digits, two for each: `encode_alloc(a,
  bytes)`, `decode_alloc(a, text)` (capitals too), `encode(out, bytes)`,
  `decode(out, text)`, and `digits(array)` for an array of bytes such as a
  digest, without an allocator.
- `archive`: reading `.tar` (ustar, pax headers, GNU long names,
  base-256 sizes), `.tar.gz` and `.zip` (stored or deflated, ZIP64,
  CRC-checked). `tar.iterate(bytes)` and `zip.open(bytes)` walk the
  entries (`name`, `kind`: `.file`, `.directory`, `.symlink`,
  `.hard_link`, `.other`; `mode`; the data, or `zip.Archive.extract(a,
  e)`); `zip.open_file(s, a, file)` reads only the central directory of
  an archive in a `fs.File` (`ArchiveFile`: `iterator()`, `extract(s, a,
  e)` reads that member from the file, `drop()`; the file stays yours to
  close); `format_of(bytes)` tells them apart; `unpack(s, a, bytes, dir,
  .{ .strip = N })` writes one out into `dir`, dropping N leading folders,
  at most `.max_size` bytes in all (4 GiB; more is `.too_large`).
  It refuses absolute paths and `..` (`.unsafe_path`) and writes links as
  copies of their target. Errors: `archive.Error` (`.archive` with a
  `Problem`: `.truncated`, `.corrupt`, `.unsupported`, `.checksum`,
  `.unsafe_path`, `.too_large`; `.compress`, `.os`, `.alloc`;
  `describe()`).
- `compress`: DEFLATE, reading and writing, and the formats around it:
  `flate` (raw DEFLATE, RFC 1951), `zlib` (RFC 1950, an Adler-32 check)
  and `gzip` (RFC 1952, a CRC-32 check; members one after the other read
  as one). Each has `compress(a, bytes, level)` and `decompress(a, bytes,
  .{ .max_size = N })` for data in memory: at most N bytes come out (1 GiB
  unless you say so; more is `.too_large`), since a small file can hold a
  huge one. The levels are `.fast`, `.default` and `.best`, which takes 5
  to 30 times as long as `.default` for 3 to 17% less. A `Compressor`
  writes to a `*mut io.Writer`: `c.init(output, level)`, `c.write(bytes)`
  as often as you like, then `c.finish()`; `c.flush()` lets who reads the
  output have all that was written so far, and `c.writer(buffer)` is the
  compressor as an `io.Writer`. A `Decompressor`: `d.init(input)` over a
  `*mut io.Reader`, then `d.read(dest)`, or `d.reader(buffer)` to read it
  as an `io.Reader` (when that fails with `.failed = .input_output`,
  `d.err` says why). Errors: `flate.Error` (`.corrupt` with a
  `flate.Corrupt` saying how, `.truncated`, `.checksum`, `.too_large`,
  `.read`, `.alloc`; small, so `std.Error` holds it), shared by the three.
  A `Compressor` takes about 500 KB and a `Decompressor` 40 KB: allocate
  them (`a.create`) or keep them in a `static`. `Adler32` and `Crc32`
  compute the checksums in pieces (`update`, `value`).

## The web and cryptography

- `http`: HTTP/1.1. `Uri.parse`, `resolve_url(a, base, link)` (where a
  relative link or redirect leads), `percent_encode`/`percent_decode`;
  `Request` and `Response` heads parsed in place; `BodyReader` (length,
  chunked or until close) and `ChunkedWriter`; `date` (IMF-fixdate);
  `status.reason`. `http.Client` opens exchanges (`open(a, method, url,
  options)`, then `response()` and `body()`) over plain TCP or TLS,
  honours `HTTPS_PROXY`/`HTTP_PROXY`/`NO_PROXY` (CONNECT tunnels), and
  `fetch(a, url, options)` does a whole request in one call, following
  redirects (one to another site doesn't take your `Authorization` and
  `Cookie` headers along). Errors are an `http.HttpError`.
- `tls`: TLS 1.3, both sides, over any `io.Reader`/`io.Writer` pair
  (usually a socket). `tls.Connection.connect(a, input, output, options)`
  runs a client's handshake and checks the server's chain against
  `options.roots` (from a `crypto.Bundle`) and `options.host`;
  `tls.Connection.accept(a, input, output, server_options)` runs a
  server's, with a certificate chain and its key: `tls.Identity.from_files(s,
  a, chain_path, key_path)` (or `from_pem`) loads them and checks that they
  match, and `id&.options()` gives the server options. Then `read`,
  `write_all`, `close`, `protocol()` (ALPN), `server_name()` (SNI, on a
  server), or `reader`/`writer` adapters. X25519 key exchange (a server
  asks again for it with a HelloRetryRequest), AES-GCM and
  ChaCha20-Poly1305: AES first where the processor has instructions for
  it, else ChaCha20, and a server takes ChaCha20 for a client that asks
  for it first. Errors are a `tls.TlsError` (alerts, certificate
  failures, `.truncated` when the peer closes without `close_notify`). No
  TLS 1.2, no RSA server keys, no session resumption yet.
- `crypto`: hashes, MACs, ciphers and signatures, all in Nox and
  written to run in constant time where secrets are involved. Hashes:
  `Sha1`, `Sha256`, `Sha384`, `Sha512`, `Blake3` (also keyed and
  `derive_key`, any output length); each has `new`, `update`, `final`
  and a one-shot `hash`, plus `digest_length` and `block_length`, so
  `Hmac(H)` and `Hkdf(H)` (`extract`, `expand`) take any of them.
  `Blake2b` too, for formats that ask for it (its digest has the length
  given to `new`). Passwords: `password.hash(a, given)` is what to keep of
  one (Argon2id, RFC 9106: `$argon2id$v=19$m=19456,...`, as other
  languages' libraries write it), `password.verify(a, kept, given)` fails
  with `.wrong_password`, and `password.key(a, given, salt)` is a key for a
  cipher; all take a `Cost` (19 MiB and 2 passes).
  `timing_safe.equal`/`is_zero`/`select`. AEADs: `ChaCha20Poly1305`,
  `Aes128Gcm`, `Aes256Gcm` (`encrypt(cipher, plain, ad, nonce, key)`
  returns the 16-byte tag; `decrypt` checks it and fails with
  `AuthenticationError`). AES-GCM and SHA-256 use the processor's own
  instructions where it has them (`cpu.has`: `.aes` with `.pclmul` or
  `.pmull`, `.sha`, `.sha2`), found when the program runs: nothing to ask
  for and no `--cpu`. Elsewhere, and in a freestanding program, code for
  any processor makes the same bytes, AES bitsliced (no tables, so its
  time says nothing about the key either) and about a hundred times as
  slow.
  `x25519` (key exchange), `ed25519` (sign, verify), `rsa`
  (PKCS #1 v1.5 and PSS verification, 2048 to 4096 bits) and `ecdsa`
  (P-256, P-384: `verify`, and `PrivateKey.sign` with RFC 6979 nonces, in
  constant time). `PrivateKey.parse_pem` reads PKCS #8 and SEC 1 keys
  (Ed25519, P-256, P-384); `pem.Blocks` walks the blocks of PEM text. `der` parses DER, `x509` parses
  certificates and checks chains (`verify_chain(chain, roots, host,
  now)`: signatures, validity, host names from subjectAltName,
  name constraints, key usage), and `Bundle` holds trusted roots:
  `Bundle.system(s, a)` loads the system store (`SSL_CERT_FILE`, the
  usual Unix files, the Windows `ROOT` store), `add_pem`, `add_der`.

## Tests and tools

- `testing`: `allocator` (`nox test` fails a test that leaves allocations
  unfreed; it sits on a `DebugAllocator`, so double frees panic), `expect`, `expect_equal`, `expect_equal_slices`,
  `expect_equal_strings` (bytes; shown quoted when they are UTF-8),
  `expect_near(expected, actual, within)` (floats),
  `expect_error`, `run_out_of_memory(work)` (runs `work`, a `proc(a:
  Allocator) -> Result(Error)`, with memory for no allocation, for one, for
  two, until there is enough: each time it must say that memory ran out, or
  do without, and free what it took), `fail()` (`x := f()? orelse return
  fail();`),
  `skip(reason)` (`return skip("needs a network"&);` counts the test as
  skipped), `Failure` (the `test` variant of `std.Error`), `is_test`
  (true in programs built by `nox test`), and `fuzz(target, options)`,
  which runs `target`, a `proc(input: *[]u8) -> Result(Error)`, on inputs
  of bytes: under `nox test` the empty input, `options.seeds` and the files
  of `testdata/fuzz/TEST/` beside the test's file; under `nox test --fuzz`
  new inputs too, until one fails (`FuzzOptions`: `seeds`, text or any
  bytes, `name` of the
  folder, `max_len`; tooling.md, "Fuzzing"); `bench(target, options)`,
  which runs `target` once under `nox test` and times it under `nox test
  --bench` (`BenchOptions`: `name`), and `keep(value)` (Zig's
  `doNotOptimizeAway`: the value is computed even if nothing uses it).
- `debug` (`print`, `println` to stderr, `assert`), `log` (`debug`, only
  in debug builds, `info`, `warn`, `err`).
- `profile`: where time goes. `Profiler.new(a, s, capacity)` sets aside
  room for `capacity` events; recording then allocates nothing and takes
  no lock (an atomic index), from any thread. `begin(name)` gives a
  `Span` whose `end()` records it (`defer span.end();`), `mark(name)` a
  moment, `count(name, value)` a value over time, `record(track, name,
  start, duration)` work timed elsewhere (a GPU's timestamp queries) on a
  row made by `track(name)`; `now()` is the profiler's clock (ns, the
  stream's monotonic clock). Each thread gets a row, named with
  `name_thread`. Names are `*str` that outlive the profiler. A full
  buffer drops later events and counts them (`dropped`); `clear()`
  starts a new capture. `write_trace(w)` writes Chrome's trace format
  (JSON), which Perfetto, chrome://tracing and Speedscope open;
  `totals(a)` and `write_summary(a, w)` sum spans by name (count, total,
  mean, max, in ms). `Profiler.off()` records nothing and reads no clock.
- `cli`: `parse(T, a, args)` reads command-line options into a struct,
  by reflection: field `dry_run` is `--dry-run`; `--name value` or
  `--name=value`; bools are flags (`--no-name` for false); numbers, a
  `char` (`--separator ';'`),
  `*str` (an argument that isn't UTF-8 is an `invalid_value`), `*[]u8`
  (any bytes, for paths), unions without payloads (by variant name) and
  optionals of them; a field without a default and not optional must be
  given. `args` is the program's without its name, `args[1..]`. A
  `Parsed(T)` holds `options` and `positional` (the other arguments, as
  bytes, all of them after `--`; `drop(a)`). `--help` and `-h` are the
  error `.help`; any other `CliError` gives the index of the argument at
  fault. `parse_or_exit(T, a, args, "tool [options] <files>"&)` prints
  the help or what is wrong, and ends the program (0, or 2).
  `usage(T)` is a `Format` listing the options, their values and
  defaults; `explain(T, a, args, problem)` the error in a sentence
  ("unknown option '--ouput': did you mean '--output'?"). A constant
  `T.about`, a list of `cli.About`, gives options a letter (`-j 4`,
  `-j4`, `-vj4`) and a text for `--help`.
- `require` (from `lib/builtin.nox`): compile-time guards, see Guards in
  the [language reference](language.md) (the predicates they use are `T.is` and `T.has`).

## Objects of the system

Windows and macOS offer much of what they do as objects, not as C
functions. These two call their methods by name; every call is written
out, so nothing is retained, released or looped over behind the program.

- `com`: COM and WinRT objects (Windows), by the interfaces that Windows'
  C headers describe (`#define INITGUID` in the header you import gives the
  ids). `start()` (`start_winrt()` for WinRT's classes) and `stop()`, once
  per thread. `create(T, class&, id&)` makes an object, `query(object, T,
  id&)` gives another of its interfaces, `release(object)` gives one back
  (nothing for null). `call(object, "Method", (a, b))` calls a method that
  answers an HRESULT and returns a `Result(Error)`; `get` returns whatever
  the method gives (a count, a handle, an HRESULT that says more than
  failure). The object isn't among the arguments. They convert as in a
  call: numbers that fit, a `Guid` or a header's `GUID`, `com.none` for
  NULL. A method the interface doesn't have, a wrong number of arguments
  (at most 12) and a wrong type are compile errors. `guid("...")` is an id written
  as the documentation does, worked out while compiling. `factory(T,
  "Windows.Globalization.Language"&, id&)` is what stands for a WinRT
  class; `hstring(text)` makes WinRT's text (`drop()`), and `text(h, a)`
  copies one into a `*mut str`. `Error` holds the HRESULT (`code`):
  `e&.fmt()` is `0x80004002`, `e.describe()` a few words. It is in `std.Error`.
- `objc`: Objective-C objects (macOS). `load("AppKit")` opens a framework,
  `class("NSWindow")` is a class (`find_class` gives null where there is
  none), and `send(R, object, "sel:with:", (a, b))` sends a message that
  gives an `R` back (`()` for nothing). Objective-C's headers aren't read:
  the types are the call's own, a wrong number of arguments (at most 12) is a compile
  error, and in debug and safe builds a type that isn't the method's stops
  the program with both types. An `Object` is never nil (nil for an `R` of
  `Object` stops the program), a `?Object` can be; `objc.none` is nil among
  the arguments. `string(text)` makes an NSString, `text(s, a)` copies one
  into a `*mut str`. `retain`, `release`, `autorelease`, and `pool()`
  (`drop()` it), as in Objective-C. `new_class(parent, "Name")`,
  `add_method(class, "name:", f&)`, `add_protocol` and `register` make a
  class whose methods are `proc.callconv(.C)(self: objc.Object, name:
  objc.Selector, ...)`; `attach(object, data)` and `attached(T, object)`
  keep an address on an object. `block(data, f&)` is a block, for methods
  that call back: `f` takes the block first, and `b*.data(T)` is `data`.
  An Objective-C exception ends the program. A method with a variable
  number of arguments (`stringWithFormat:`) can't be sent more than those it names.

## Pages and windows

- `js`: JavaScript's values in a program for a page (wasm32-freestanding),
  with the glue `nox build --js` writes (tooling.md, "JavaScript glue"):
  `Object`, a value the page holds for the program (`drop()`,
  `text(a)`: `String(value)` copied in, a `*mut str`), and `Bytes` (`.{ .data = b }`),
  bytes JavaScript gets as a Uint8Array (every other `*[]u8` is a string).
- `WindowHandle` (std/window_handle.nox): what a GPU needs from a window,
  the window system's own handles (Rust's raw-window-handle): `.xcb`
  (`connection`, `window`), `.xlib` (`display`, `window`), `.wayland`
  (`display`, `surface`), `.win32` (`hinstance`, `hwnd`), `.metal_layer`
  (a `CAMetalLayer`) or `.canvas` (a page's canvas, by the number its glue
  gives it). A window library gives one and a GPU library takes it, so
  neither imports the other; std calls nothing through its pointers.
