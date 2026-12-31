# Safety catalogue

What in Nox can lead to undefined behaviour (UB) or to aliasing surprises,
and, for each, where it is caught: at **compile time**, at **run time** in
`debug` and `safe` builds, or **not at all**. Nox's stance is Zig's: the
compiler refuses what it can see is wrong (four rules, named at the end
of this page, also refuse some correct code), and the rest is checked at
run time when that is cheap. The goal of this page is to keep the "not at all"
list visible, and as short as possible.

Keep it current: a change that adds, closes or narrows a hole updates its
row here (and the [language reference](language.md), which stays the normative text).

Status as of 2026-12-12, after a pass over what was added since the section
6 follow-ups of 2026-12-11: `Ended` and the niche types, `union.open`,
`struct.opaque`, typed registers, `linksection`, panics without an OS, no
code before `main`, `set_runtime_safety` for a file, `u128` as two halves,
and the native backend; rules C15 and C16 added and C5 widened 2026-12-27,
rule C17 added 2026-12-30. Rows marked *verified*
were tried with stage 0 on 2026-12-08 or 09, or with stage 1 on 2026-12-12.

## Build modes

- `debug` (default) and `safe`: every check in section 1 runs and panics
  (exit code 134) with a message.
- `fast` and `small`: those checks are gone; breaking the rule is UB, and
  the optimizer may assume it never happens.
- `builtin.set_runtime_safety(enabled)` turns the checks on or off for the
  rest of the enclosing block, in any mode, or for every procedure of a
  file when it is called at the file's top level. An `off` block is a
  `fast` island: everything in section 1 becomes UB there; a file that
  calls `set_runtime_safety(true)` at its top level stays checked in a
  `fast` build. The setting goes with the code: instances of a generic
  procedure or method keep the setting of the file that declares them,
  wherever they are used (*verified* 2026-12-12).
- Every failed check calls `options.panic` (`std.Options`; by default it
  prints the message and exits with 134, or without an OS prints to the
  console if there is one and traps). A check that fails inside the
  handler stops the program at once (`panic: another panic while
  printing one`, *verified* 2026-12-12), so a handler can't recurse.
  `options.checks = .trap` makes a failed check trap without a message.
- The native code generator (the default on the common targets) makes the
  same checks as a build through C: R1, R4 to R10 and R13 *verified*
  2026-12-12. `u128` and `i128` keep R4 to R7 where C has no
  128-bit integers and they are two 64-bit halves (*verified* with
  `-DNOX_SOFT_128`); atomics refuse them.
- `--sanitize` adds the C compiler's AddressSanitizer and UBSan
  (`--sanitize=thread` for ThreadSanitizer). It isn't part of the
  language's guarantees, but it is the backstop for most of section 3.

## 1. Checked at run time (UB in `fast` and `small`)

| # | Operation | Check |
|---|---|---|
| R1 | Indexing or slicing an array, slice or pointer to array out of bounds | `index out of bounds` |
| R2 | `x?` on `null` | `attempt to unwrap null` |
| R3 | Reading an inactive variant of a tagged union | `access of inactive union variant 'b' (it holds .a)`; a Result's `.ok` holding an error names it: `access of '.ok', but the Result holds the error .not_found` |
| R4 | Integer overflow (`+ - * -x`, and `Vec` items) | `integer overflow`; `wrapping` and `checked` namespaces are the defined alternatives |
| R5 | Division or remainder by zero | panics |
| R6 | Shift by the bit width or more | panics |
| R7 | `T.from(x)` when `x` doesn't fit (also NaN and infinities to an integer, *verified*) | `value does not fit` |
| R8 | `T.from` making a pointer from an integer or a C pointer that is null | `null pointer` (a known 0 is a compile error) |
| R9 | `T.from` making a pointer that needs more alignment than its source guarantees | `incorrect alignment` (a known address is checked while compiling: `(*mut u32).from(0x4000_0002)` is an error, 2026-12-12) |
| R10 | `noalias` argument overlapping another argument (unless both are read-only) | `noalias argument ... overlaps` |
| R11 | `Vec(N, T).from(slice)` / `v.store(dst)` with the wrong length | panics |
| R12 | Reaching the end of a procedure that must return a value | compile error where the compiler sees it, panic otherwise |
| R13 | Stack overflow, or a read or write of memory the program doesn't have (a bad pointer from U7, a stale one from U2) | `stack overflow`, `segmentation fault at address 0x...`, after flushing what was printed. Programs and tests; overflows on the main thread, on threads `std.thread` started, and on `Evented` tasks' fiber stacks on POSIX (each has a guard page); not under `--sanitize` (its handlers report it) |
| R14 | Bytes taken as text that aren't UTF-8: `(*str).from(bytes)`, `(*mut str).from`, `text.part(lo, hi)` cutting a character in two (`String`'s own edits check in every build) | `(*str).from: byte 0x.. at index N isn't UTF-8`, `str.part(lo, hi): the range cuts a character in two` (constant bytes: `str.from` and literals are compile errors) |
| R15 | `char.from(n)` with a number that is no character's (a surrogate, or above 10FFFF) | `no Unicode character has this number` (a constant is a compile error; `char.new(n)` gives null) |

## 2. Caught at compile time, but only the certain cases

These are errors when the compiler can be sure within one procedure.
Everything else compiles and is listed in section 3.

| # | Rule | Caught | Not caught |
|---|---|---|---|
| C1 | Reading an uninitialized local | read before every path assigns it | a partly written struct or array (writing any part counts as all of it); heap memory (`0xAA` from `DebugAllocator` in checked builds); a `static` declared `undefined`, which holds zeros in every mode: no code runs before `main` to fill it (*verified*, and kept so by the person's choice, 2026-12-12: `0xAA` would cost its size in the executable, flash on a chip) |
| C2 | Using a variable after `drop` (`p* = undefined` at the end of a callee), or after a call that frees it (`p = undefined` at the end of a callee: `a.free(s)`, `a.destroy(node)`, and procedures of the program that end that way) | in the same procedure, on every path through the call: a read; and since 2026-12-27 a field (`s.list`, `a.free(this*.buf)`), what a pointer leads to (`this*.list`), another name for it (`p := list mut&`), a second `drop`, a call given it as `x mut&` whose body reads it before it writes it (`list mut&.append(a, 1)`, up to four calls deep), a use after the block whose `defer` dropped it, a `defer` that drops it again, and a loop's next turn; what lies in an optional or a union (`x? mut&.drop(a)`), and a `static` until the next call | an item of an array; a variable that a closure uses; a use inside a branch of what only another branch dropped; what a pointer leads to, once another pointer that may lead there was written or handed on; a procedure that frees without saying so; for copies of the pointer, C15 |
| C3 | Returning the address of a local, a parameter or a temporary | `return x&`, `return a&[0..2]`, `return .{ .p = x& }`, `return f()&` (a value kept in a temporary), `return [x, y]&` and `return [0, 0] mut&` (a literal with run-time values, or writable, is a temporary; one known whole at compile time is static, read-only memory), through a local never reassigned, through a call one step deep (`return id(x&)`: `id` only returns its pointer parameter, a part of what it points to, or `null`) | through a call that returns anything else, or two calls deep; through a local that is reassigned |
| C4 | Storing a local's address where it outlives the procedure | in a global or a `static`; through a pointer parameter (`h*.p = x&`, also `h*.p = id(x&)`) when nothing that can run later mentions `h` (a later statement, the loop around it, a `defer`) | when something later might replace it (`work(h)`); in a struct reached through any other pointer; in a heap object |
| C5 | A pointer into a container used after a call that may move its memory, or the container growing while a loop goes over it | a call on the container that takes an allocator, anywhere later in the procedure on a path through the call (after an `if` or a loop that made it), or in a loop's next turn; since 2026-12-27 however the pointer was taken (`orelse return`, `if ... => p:`, `for p: in list.elems`, assigned later, `list.elems[i]`), through copies, iterators and what a call returns (`get_or_put`), and for a container in a field, behind a pointer, in an optional or in a union (`this*.items`, a `*mut List(T)` parameter, `cache? mut&.put(a, k, v)`). A method that takes an allocator but only changes other fields (`state.log(a, text)`) is told from its body, and a pointer that came out of the container by value (`nodes mut&.pop()?` of a `List(*mut Node)`) from its type | in another procedure, or grown by one (`p := this*.items.elems[0]; try this.add(a);`); a pointer stored in an array, a field or behind another pointer; a container that keeps its allocator, so its methods take none; a container reached by two names; a pointer kept outside a loop that the loop's end makes stale for its next turn (only what the loop goes over). It says "may": it can't tell that an earlier `reserve` left room |
| C9 | A pointer to a block's local used after the block | `if c { y := 3; p = y&; } p*` (unless `p` was reassigned) | through a copy of `p`, a field, or a call |
| C10 | A thread given a local's address outliving the local | `t := try Thread.spawn(a, f, (x mut&,))` without a later `t.join()` (also `u.join()` after `u := t`), a dropped `Thread`, `t.detach()` | a `Thread` kept somewhere else, which may be joined from there: stored (`w* = try Thread.spawn(...)`, `[t, u]`), given to a procedure (`all mut&.append(a, t)`), joined by a local procedure; addresses inside structs passed as arguments |
| C11 | Making a read-only pointer writable | `T.from` refuses it; `(*mut T).unconst(p)` is the one way, and only adds `mut` | what is written through it (U5) |
| C12 | Pointer casts producing invalid values | `T.from` between pointers to two different types refuses a target type with a niche (`(*bool).from(x&)` with `x: u32`, `(*NonZero(u32)).from(x&)`, *verified* 2026-12-12; `bitcast` refuses them too) | casts from untyped bytes (`[*]u8`) and between a `struct.ordered` and its first field, which stay allowed (U6) |
| C13 | A local handed to a thread used before the join (a data race) | `t := try Thread.spawn(a, f, (x mut&,))`, then any use of `x` before `t.join()` on some path: reading, writing, `x&`, a second spawn (`x.len` and `x.type` are fine). A `defer t.join()` gives `x` back when its block ends, and a later `defer` that uses `x` is refused (it would run first). Exempt: locals whose type holds a `Mutex`, `Condition`, `SpinLock` or `atomic.Value`, which exist to be shared | a `Thread` kept somewhere else (C10), or a spawn not unwrapped with `try` (`r := Thread.spawn(...)`); other pointers to `x` (`q := x mut&` before the spawn); `x&` handed out read-only while the procedure writes `x`; uses inside closures; an exempt local's fields that its lock doesn't guard; a spawn in a loop joined after it |
| C14 | An `extern` declaration that disagrees with the C header | an `extern` written by hand that the program uses, when an imported header declares the same name: the number of parameters, `..`, and for each parameter and the return its kind (integer, float, pointer, aggregate), size and pointer depth (a `void` return on the Nox side may drop a result). Only against the headers of the target being built: `nox check --target x86_64-windows --cc x86_64-w64-mingw32-gcc` checks the Windows side from Linux (it found MinGW's `read`/`write` taking an `unsigned int` count, 2026-12-11) | headers not imported; other targets' headers; signedness and `const`; what a struct holds (only its size) |
| C15 | Memory freed while a copy of its pointer goes on (2026-12-27) | returned past the `defer` that frees it (`defer list mut&.drop(a); return list.elems;`: the value is made first), as itself, a part of it (`s[1..]`, `node*.name&`), the whole container, a field of a literal, or through one call (`return m&.get_ptr(k)`); read after the free through another local (`s := list.elems; list mut&.drop(a); s[0]*`, `q := p; a.destroy(p); q*`), or after the block whose `defer` freed it. What a `drop` frees is read from its body: `a.free`/`a.destroy` of a field, `drop`s of fields, when it ends with `this* = undefined;` | a copy kept in an array, a struct or behind a pointer; a container changed since the copy (assigned, `mut&`), or that a closure, another `defer` or a pointer kept elsewhere may change; a copy made outside the loop that frees or returns; a `defer` that frees under a condition; what a `drop` frees only sometimes (the last of several owners; after an early `return`), or one by one in a loop; memory of an arena that is dropped (`arena.allocator()`); a call that returns a pointer two calls deep |
| C16 | A pointer to the value inside an optional or a union, used after that was set to null or to another variant (2026-12-27) | `p := x? mut&; x = null; p*`, in the same procedure, on every path through the assignment, a loop's next turn and a `defer` included: read, written, or given to a procedure. The pointer comes from `x? mut&`, `x?&`, `u.name mut&`, a field further in, `x? mut& orelse return`, `if x? mut& => p:`, `switch u { .a mut& => p: }`, or is a copy of such a pointer (`q := p`); `x` is a local, a `static`, a field, or what a pointer leads to; it is set by `x = null`, `u = .b`, `u.b = v`, or in a struct (`game = .{ .stage = null }`). A new value of the same variant is where the old one was, so `p` is still good after that | set by a procedure that is called; a `static`, once any procedure was called after it was set; after a test of `x` that follows (`if x == null { return; }`: `x` has a value from there on), or any other read of the whole `x`; a slice of an array in `x`; `x` in an array; a pointer kept in a struct, or assigned more than once |
| C17 | An operation of section 1 that can only panic once the program gets there (R1 to R7), and a `std.assert` that can only fail (2026-12-30) | by what every path to it says of the values: `x = null; x?`, `if x == null { x?; }`, `u.b` where `u` holds `.a`, `s[s.len]`, `s[3..1]`, `for i: in 0..=s.len { s[i]*; }` (some turn of a loop that nothing leaves early), `x: u8 = 200; x += 100`, `n / d` with `d = 0`, a shift by the width or more, `u8.from(300)`; in fields and arrays of locals, in both branches of an `if`, and one call deep: `divide(10, 0)` where the callee's first statements divide by that parameter, `list mut&.remove(0)` right after `list: std.List(i32) = .{ };`. It counts in code that may not run (a branch nobody takes), as it could only fail there; not in branches left out while compiling. In generic code it counts where every instance would fail (`if i >= s.len { s[i]*; }`), or where the instance gets for sure (`a: [N]i32`, `for i: in 0..=N { a[i]; }`): what only this instance's size, type or procedure makes fail, behind a test, may be code it never gets to (`while to > 0 { out[to] = out[to - 1]; ... }` with one item), and the generic code can't leave it out (2026-12-31). Where the program turned the checks off (`set_runtime_safety(false)`), nothing is said | what depends on a value the program is given; a `static`; what a called procedure, a closure or a pointer may have changed; `if`s that say something of two values at once (`if a == b`); two calls deep; past the first loop, `switch` or `try` of a callee; numbers with a fraction. `std.panic(...)`, `std.unreachable()` and an assertion of a constant (`std.assert(false)`) compile: they say that the program stops there |
| C6 | A closure outliving its procedure, or aliasing its callee's arguments | it has no address (`f&`), can't be stored, returned, given to a thread, or to a procedure with `noalias` parameters; exclusivity at the call (A4) | nothing known: the closure itself can't escape |
| C7 | `bitcast` between types of different sizes or without a fixed layout | always (`bool.bitcast(u8)` is refused) | |
| C8 | `printf`-family formats (`-Wformat`) | format written at the call | format built at run time |

## 3. Not caught (UB, or garbage, in every build mode)

The holes. Each says what helps today. `nox audit` lists the sites of
U1, U5, U6, U7, U10, U12, U15 and U16 in a program ([tooling reference](tooling.md#audit)).

| # | Operation | Today |
|---|---|---|
| U1 | Indexing, arithmetic and slicing of many-item pointers `[*]T` (`mp[10]*`, `mp[0..100]`, *verified*); an `Ended(T, s)` (`c.str`) whose sentinel isn't there: one taken on trust (`P.from(raw)`), or one whose sentinel was overwritten after `P.within(items)` found it (`s := c.str.within(buf&[..])?; buf[2] = 33;` then `s.len()` reads past `buf`, *verified* 2026-12-12) | nothing: there is no length to check. Keep `[*]T` at the C boundary, and an `Ended` over memory nothing writes; `--sanitize` |
| U2 | Dangling pointers not covered by C3 to C5, C9: from a call, in heap objects, stale pointers across procedures | `--sanitize`; `0xAA` poisoning makes some reads obvious; R13 when the memory is unmapped |
| U3 | Use after free, when not caught by C2 or C15 (through an array, a pointer kept in a struct, another procedure) | `std.heap.allocator` fills what is freed with `0xAA` in checked builds (the first 4 KiB of a large block, done 2026-12-27), so a stale read shows garbage and a pointer read from it faults, until the block is given out again. `DebugAllocator` (checked builds) poisons freed memory with `0xAA`, keeps the last 64 freed blocks (up to 1 MB) out of reuse, and panics when one it releases was written (`write after free`). Under `--sanitize` or Valgrind it marks freed and held blocks inaccessible, so they report reads too. `.reuse = false` keeps every freed block until `drop` (no address is given out twice; a write panics at `drop`); `.guard_pages = true` gives each block its own pages and makes them inaccessible when freed, so any later read or write faults (R13). Without those, a read, or a write to a block already released, goes unseen |
| U4 | Double free, foreign free, wrong size, when not caught by C2 (`a.free(s); a.free(s);` is) | `DebugAllocator` and `std.testing.allocator` panic; UB with `allocator` and `c_allocator` |
| U5 | Writing through `(*mut T).unconst(p)`: UB if the memory is read-only (string literals, constants) or someone relies on it not changing | visible at the call (C11), checked by nothing; the standard library uses it once (`Reader.fixed`) |
| U6 | Reading memory as a type with a niche when it doesn't hold a valid value: through bytes, `union.raw`, a `struct.ordered` that isn't really there, C | an invalid union tag is caught when it is used in checked builds (`switch` panics with `switch reached an impossible value`, a variant read with `access of inactive union variant`); an invalid `bool` is caught by `--sanitize` (UBSan: `load of value 7, which is not a valid value for type '_Bool'`) but not by checked builds, where a 7 makes both `if b` and `if !b` true (*verified* 2026-12-09); an odd-width integer out of range (`u7` holding 200) by nothing; a `NonZero`, `NonMax`, `NonNan` or `Ended` holding the value it goes without (written as the other member of a `union.raw`, by C, or by `X.from` in a `fast` build) by nothing either, and an optional of it then reads as `null` (*verified* 2026-12-12). A `union.open` has no such values: every tag value is one. `std.mem.from_bytes(T, bytes)` and `view_bytes` check every `bool`, tag, integer width and missing value of bytes from outside once, and give `null` when one is wrong. C12 refuses the casts between typed pointers, `bitcast` refuses these types, `nox audit` lists the rest |
| U7 | `(*T).from(address)` to memory that isn't a `T` (beyond R8 and R9), a handle of a `struct.opaque` included: any pointer converts to `*H`, and back | nothing |
| U8 | Data races beyond C13; a thread outliving a local in the cases C10 doesn't see; a `static` shared between `main` and an interrupt handler (`options.interrupts`) without an atomic or a volatile pointer: the handler runs between any two instructions, and a plain flag read in a loop may be read once (C's rules) | `--sanitize=thread` (not on Windows: no TSan there); nothing on a chip |
| U9 | Stack overflow in `fast` and `small` builds, in a library, or on a thread C code started; without an OS, in every mode: with the linker script the build writes, the stack sits below the statics and runs off the start of RAM, which faults on most chips but not on all (QEMU's boards ignore those writes); with a script of the program's own (`-T`), it usually grows down from the top of RAM into `.bss` and `.data`, overwriting statics silently | the OS kills the program; checked builds of programs report it (R13); on chips, the written script's layout (flip-link's); `nox stack` tells the most a program can use, or the recursion that has no limit, and `nox size` how much RAM the statics leave |
| U10 | `extern` procedures and variables, variadic C calls beyond C8, `builtin.assemble` (global assembly; inline assembly that changes a register its `changes` don't list, writes memory with `.memory = false`, leaves the stack unbalanced, writes below the stack pointer where a red zone is kept, or reads an output it hasn't written), `std.os.linux.syscall` (inline assembly: the kernel reads and writes memory through the addresses it is given) | C14 checks a hand-written `extern` against an imported header; inline assembly's operands are checked (registers that exist and aren't the stack or frame pointer, sizes that match, no register given twice); beyond that, the C side's rules apply, and `nox audit` lists each use |
| U11 | `volatile` and atomics used wrongly | not UB by themselves (C11 rules), but wrong orderings are logic bugs; two warnings catch the common shapes (a `volatile` pointer made plain, Dekker's store-then-load, section 6), TSan the rest. `volatile` is never lost otherwise: `unconst` keeps it, and a field's address through a volatile pointer is volatile (*verified* 2026-12-12) |
| U12 | Everything in section 1 inside `fast`, `small` or `set_runtime_safety(false)` (in a block, a procedure or a whole file) | by design |
| U13 | Writing one field of a typed register (`chip.UART0*.CTRL.TXEN = true`): it reads the whole register, changes the field and writes it all back. In a register whose type doesn't list its flags that clear when written as 1 (a `struct.packed` without `.ones_clear(mask)`, written by hand or from an SVD file that doesn't say), every such flag read as 1 is cleared too; flags that clear when written as 0 (STM32's `rc_w0`) are written back as read, so one set between the read and the write is cleared; a read with an effect (a data register's FIFO, flags cleared by reading) happens; an interrupt that writes the register between the read and the write loses its change | the type's `ones_clear(mask)` bits are written as 0 (done 2026-12-12; `tools/svd2nox.nox` writes it from `modifiedWriteValues` oneToClear, oneToSet, oneToToggle); for the rest, nothing: write such registers whole (`REG = .{ ... }`, giving each flag the value that leaves it), and mask interrupts around shared ones |
| U14 | What a `linksection` does is the linker script's: a writable `static` in a section the script puts in flash (`.rodata*` in `cortex_m.ld`) faults or loses its writes; an initialized `static` or a procedure in a section the start-up doesn't copy to RAM (anything but `.data*` and `.ramfunc*` there) reads or runs whatever RAM holds; a value other than 0 in a `.bss*` section is refused by gcc and Clang, but reported as a "nox bug" (*verified* 2026-12-12) | nothing; `nox size` shows where each symbol went |
| U15 | Text that isn't UTF-8: bytes taken as text without a look (`(*str).from_unchecked(bytes)`), bytes written through `text.bytes_unchecked()` that break it, `(*str).from` in `fast` and `small` builds, a `*str` C hands back | garbage, not a memory error: std's text procedures never step outside the text on bad bytes (they read U+FFFD, split in odd places); `nox audit` lists the two unchecked forms ("UTF-8 on trust") |
| U16 | A file mapped into memory (`file.map(s)`, `std.os.map_file`, `std.os.map_shared` and `map_shared_mut`): its `bytes` are a `*[]u8` the program can't change (or, `map_shared_mut`, a `*mut []u8` it can), but another program can: one that writes to the file changes what they hold (between two reads of the same byte, too), and one that shortens it makes a read past the new end stop the program (SIGBUS; an access violation on Windows) | garbage or a stop, not a memory error: the length is fixed when mapping, and bounds checks use it; `nox audit` lists each call ("mapped file"). Decided 2026-12-15 (issue #21, the person's choice): a plain name listed by the audit, not an `_unchecked` one |

## 4. Aliasing rules

Nox has no borrow checker. A pointer may alias anything, like C without
`restrict`, except where a rule below says otherwise.

| # | Rule | Status |
|---|---|---|
| A1 | `noalias` parameters don't overlap other arguments | checked at run time (R10), UB in `fast` and `small` |
| A2 | A by-value parameter never changes during the call. Large ones are passed by pointer when the callee never writes them; the caller passes a copy unless the variable's address is taken or a closure uses it | holds (`f(b, b mut&)` and `f(b, proc() { b.x[0] = 5; })` keep `a` unchanged; the closure case was a bug, fixed 2026-12-08, `tests/lang/closures.nox`) |
| A3 | A closure can't go to a procedure with `noalias` parameters | compile error (C6) |
| A4 | A closure that changes a local can't be given in a call that also passes a pointer into that local (`each_item(data&[..], proc(x:) -> { data[0] = x })`); reads are free. Exclusivity, as in Swift | compile error (`tests/errors/closure_exclusive.nox`). Without it this would be ordinary aliasing, not UB: the rule is there to stop surprises |

## 5. Cheap ways to shrink section 3

Done on 2026-12-08, as decided: 1 (R13), 2 (C9), 3 (C11,
name `unconst` chosen over `builtin.const_cast` and a `std.mem`
shorthand), 4 (C12, from untyped bytes still allowed so allocators keep
working), 5 (C10), 6 (C5 follows paths).

Then 7 (U3: the `DebugAllocator` quarantine, `quarantine_frees` and
`quarantine_bytes`, 0 turns it off) and 8 (R13 on the threads
`std.thread` starts: each gets a stack for the crash handler).

Open:

9. **U3, C2**: stack traces at allocation and free in `DebugAllocator`
   (Zig records them, so a double free shows all three places). Done
   2026-12-12 (the person chose Nox's own names over addr2line):
   `builtin.call_stack` reads the stack with libgcc's unwinder (the start
   of each procedure; machine code follows its frame pointers),
   `builtin.proc_name` names them from a table of the
   program's procedures, so a leak prints `allocated in:` and a double
   free `freed before in:` and `allocated in:`, as procedure names and
   files (no lines yet: those wait for the native backend's debug info).
   Checked builds with an OS; none in `fast`, on bare metal or in
   WebAssembly.

## 6. Plan for what stays in section 3

Proposed 2026-12-09, decided and built 2026-12-11 (each row says what
became of it). For each hole, what is
reasonable later, in three layers: the **compiler** (errors and lints,
at no run-time cost), **checked builds** (`debug`/`safe` run-time
checks), and **tools** outside the build. Questions marked *ask* are
language decisions for the person.

| # | Compiler | Checked builds | Tools |
|---|---|---|---|
| U1 `[*]T` indexing | Decided 2026-12-11: no lint. The compiler has no such site and std 13 (in `list` and `mem`, all reviewed), so `nox audit` listing them is enough. `Ended`: `P.within(items)` is the checked way in, and `nox audit` lists `P.from(raw)`; a sentinel overwritten later is aliasing the compiler doesn't follow (as for any pointer) | Nothing cheap: there is no length | `nox audit` (below) lists every site; ASan |
| U2 dangling pointers | Done 2026-12-10 (C3, C4): a procedure that returns a pointer derived only from a pointer parameter (`id(x&)`) carries the argument's lifetime, so `return id(x&)` is an error, and so is `h*.p = x&` with `h` a parameter when nothing later can replace it. Still no annotations | Decided 2026-12-11: no generation-check mode (pointers carrying a counter would change every pointer's size and cost every load). `DebugAllocator`'s options cover it instead (U3) | ASan; `nox audit` |
| U3 use after free | Done 2026-12-09 (C2: `p = undefined;` in the callee). Done 2026-12-27 (C15): copies (`q := p`, `s := list.elems`) are followed, and a `return` is compared with what the pending `defer`s free. Next: infer it, so a procedure that frees its parameter on every path needs no line | Done 2026-12-11: `DebugAllocator` options `.reuse = false` (never gives an address out twice, Zig's choice, as an option) and `.guard_pages = true` (each block on its own pages, inaccessible once freed). Stack traces at alloc and free done 2026-12-12 (item 9) | Done 2026-12-11: `DebugAllocator` marks freed and held blocks for ASan and Valgrind (`nox_rt_mark_freed`; nothing when neither is there) |
| U4 double / wrong free | Same as U3 (done: a second `free` of the same variable is an error) | Already panics in `DebugAllocator`; nothing for `allocator` and `c_allocator` | ASan |
| U5 `unconst` writes | Nothing more: it is visible | Writes to string literals and constants already fault (they are read-only data); nothing else is cheap | `nox audit` |
| U6 invalid bit patterns | Done 2026-12-11, in the library rather than a builtin: `std.mem.from_bytes(T, bytes) -> ?T` (a copy) and `view_bytes(T, bytes) -> ?*T` (in place, when aligned) check the length and every `bool`, union tag and integer width once, and give `null` when one is wrong. Types holding pointers, slices or optionals are a compile error: bytes from outside can't hold them | Not a check on every load: tags are already checked where they are used, and checking each `bool` or `u7` read through a pointer would touch every load path for a hole only deliberate reinterpretation opens (decided against on 2026-12-09, see below) | UBSan (`--sanitize`) checks `bool` loads; `nox audit` lists every site |
| U7 wrong pointee | Nothing (it is what `T.from` from an address is for) | Nothing cheap | `nox audit` |
| U8 data races | Done 2026-12-11 (C13), the narrow rule: a local handed to `Thread.spawn` as `*mut` is the thread's until the join, unless its type holds a lock or an atomic. No `Send`/`Sync` marks: they would put a property on every type for a rule most programs never meet. Proposed 2026-12-12 for chips: a warning for a `static` that a procedure reached from `options.interrupts` writes and other code uses, unless it is an atomic, behind a volatile pointer or a lock (the call graph of `nox stack` tells which code runs in handlers) | Nothing cheap | TSan (`--sanitize=thread`); a lock-order checker in `std.thread.Mutex` for debug builds (deadlocks, not races) |
| U9 stack overflow | Done 2026-12-10: `nox stack` ([tooling reference](tooling.md#stack)) gives the worst case from `main` for the build that would be made (gcc's frames, the program's calls, calls through pointers by type, Formats by where they were made), the recursions that have no limit and what each round costs, and `--limit BYTES` for build scripts. `std.sort` no longer recurses (2026-12-11: an explicit stack of 64 ranges), so `nox stack` bounds it | Already reported (R13) on hosted targets. On chips, done 2026-12-12 (the person chose it over a stack canary): the linker script the build writes (`cortex_m.ld`) puts `.data`, `.bss` and `.noinit` at the top of RAM and the stack below them, so an overflow runs off the start of RAM and faults in every mode, at no cost (Rust's flip-link, in one link: the script computes where the statics start from their sizes). Left: chips with something writable below RAM, and scripts of the program's own | `nox stack` |
| U10 C and assembly | Done 2026-12-11 (C14): `extern` signatures against the C header when one is imported (kinds, sizes, pointer levels). Done 2026-12-13 with inline assembly: its operands are checked (each register exists on the target and isn't the stack or frame pointer, a value has its register's size, no register is an operand twice or both an input and a changed register), outputs never share a register with inputs, and memory and the flags count as changed unless the program says otherwise | Nothing: what the text does is the processor's | The C side's own tools; `nox audit` |
| U11 atomics, `volatile` | Done 2026-12-12, two warnings ([tooling reference](tooling.md), Warnings): `(*mut T).from(p)` dropping `volatile` (through `usize` says it is meant); a store to one variable, then a load of another, without `.seq_cst` on both or a `.seq_cst` fence between, warned only when the program also has the mirror pair, so a lone flag-then-check isn't flagged (broader than the planned "`.relaxed` store" rule: `.release`/`.acquire` is the usual Dekker mistake; narrower in needing the mirror) | Nothing | TSan |
| U12 checks turned off | `nox audit` lists every `set_runtime_safety(false)`. Done 2026-12-12 (decided by the person after comparing with Zig): `builtin.set_runtime_safety(true);` at a file's top level keeps the checks in every procedure of the file in `fast` and `small` builds; `false` there turns them off for the file, and `nox audit` lists it. No build flag; a per-module build setting may come with the build system | — | — |
| U13 register field writes | Done 2026-12-12 (the person's choices: mask them, as a modifier on the register type): `struct.packed.ones_clear(mask)` lists the bits a write of 1 changes, a field write writes them as 0 instead of what it read (svd2rust's way), and `tools/svd2nox.nox` writes the mask from the SVD file (oneToClear, oneToSet, oneToToggle). Left: the mirror case, bits a write of 0 changes (zeroToClear...; svd2rust writes them as 1), which would need a second mask; reads with an effect stay documented (svd2rust has them too). Read-only and write-only registers aren't enforced either (open since the registers were added) | Nothing | — |
| U14 `linksection` | Proposed 2026-12-12: check a name against the script the build writes (`cortex_m.ld`): a writable `static` in `.rodata*`, a value other than 0 in `.bss*`, a section the script doesn't place are errors (a `-T` script of the program's own can't be read); `nox audit` lists every `linksection` | Nothing | `nox size` |
| U15 text on trust | Done 2026-12-14 (issue #5, the person's design): `str` is its own type, bytes that are UTF-8; bytes become text only through a check (`str.from` while compiling, `(*str).from`, `(*str).parse`), and a literal that isn't UTF-8 can't be a `str`; a `*mut str` has no `s[i] = x` and no implicit `*mut []u8` | R14 | `nox audit` |
| U16 mapped files | Done 2026-12-15 (issue #21): `nox audit` lists each `file.map` and `std.os.map_file` (and `map_shared`/`map_shared_mut`, issue #93) | Nothing cheap: the OS gives no lock that every other program respects | `nox audit` |

**`nox audit`**: a command that lists, per file and line, every place
that uses a feature from section 3: `[*]T` indexing and arithmetic,
`unconst`, `T.from` making a pointer from an integer or from bytes,
`union.raw` reads, `extern` calls, `builtin.assemble`,
`set_runtime_safety(false)`, text taken on trust. It changes nothing in the language: it is
how a Zig-style language gets most of what Rust's `unsafe` keyword gives
(finding the risky code to review), without marking it in the source.
Decided 2026-12-09: the audit tool only, no `unsafe { }` blocks or
other markers in the source. Done the same day ([tooling reference](tooling.md), Audit;
`tests/audit/`).

Suggested order (cheapest and most useful first): `nox audit` (done); the U3/U4 "free makes it undefined" rule (done); the U9 stack
report (done); the U2 one-step lifetime rule (done). The heavier items
were decided on 2026-12-11: no generation checks (allocator options
instead), the narrow hand-off rule (C13), `std.mem.from_bytes`, and the
header check (C14). U11 lints, U12 per-file checks and item 9 done 2026-12-12. The pass of
2026-12-12 over the newer features opened U13 and U14 and the chip side
of U9 and U8, each with a proposal in its row; the chip side of U9 (the
stack below the statics) and U13 (`ones_clear`) are done.

**What it costs** (measured 2026-12-11 on Linux, gcc 13.3, on the compiler
itself, built through C; with Nox's own optimizer, which makes many checks
once instead of in every turn of a loop, [the
ledger](https://neperion.github.io/noxlang/blog/the-ledger/what-safe-costs.html)
has newer numbers). At compile time, the rules of section 2 are about 2% of
`nox check` (2.9% before the type walk behind C5 was cached; C13 and C14 add
less than 0.1%). In `debug` and `safe` builds, the run-time checks of
section 1 run about 9% more instructions and error-return traces about 8%
more (the compiler built `fast` is about 15% quicker than built `safe`);
tight numeric loops pay most (a matrix multiply +42%), ordinary code a few
percent. They also make the C larger (+7% for the checks, +17% for the
traces) and gcc slower on it (+9% and +32% at `-O2`). `fast` and `small` pay
nothing. The language cost is zero annotations: every rule above works on
code as written, and C1, C5, C13 and A4 are the ones that can refuse correct
code.

The U6 load check was dropped on 2026-12-09 after measuring what is
already caught: union tags are checked where they are used, `--sanitize`
checks `bool` loads, and the remaining cases (`bool` without sanitizers,
odd-width integers) only arise from reinterpretation that `nox audit`
lists. A check on every load would cost every pointer read in checked
builds and a lot of code in both compilers, for that remainder.
