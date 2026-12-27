# Roadmap

The first goal was **self-hosting**: the compiler written in Nox, compiling
itself, still producing C. It was reached on 2026-12-10 (phase 5). Since
then the compiler makes machine code itself for the common targets, with an
optimizer and linkers of its own. This page describes the compiler as it is,
then keeps the analysis of the Python compiler it started from, what Nox and
its library were missing, and the phases of the port. Each phase ended with
something that could be checked.

The [language reference](language.md) ("Not implemented") and [Nox and Zig](../compare/zig.md) list the open
items from the language's side.

## Vision

- A general-purpose low-level language that works freestanding (no OS,
  no C library) and is a fully fledged systems language on top of an OS.
- Self-hosting, then a backend of its own, with C kept for every target
  it doesn't cover.
- Memory and IO: Zig's model (explicit allocators, runtime safety checks;
  `std.Stream` for everything that waits). Whatever the documentation
  calls an error and the compiler can detect, is a compile error.
- Compile time stays as it is: types come from procedures returning
  `type`, reflection and constraints; no building types from
  descriptions.
- Platforms: Linux, macOS and the BSDs, and Windows.

## Where the compiler is today

**Size.** `compiler/` is about 178,500 lines of Nox in 143 files
(2026-12-27), of which the optimizer (`opt*.nox`) is 27,400, the C
backend (`cgen*.nox`) 12,300 and C header import 3,100. The standard
library is about 52,900 lines.
The [compiler internals](internals.md) have the file-by-file map.

**Pipeline.** Source → tokens → syntax tree → lint → **checker**, which
resolves names, decides every type, monomorphizes generics, folds what is
known at compile time (running procedures in `ctrun.nox` when needed) and
produces a **typed form** (`typed.nox`: every conversion and safety check
explicit). From there, on x86-64 Linux and Windows, AArch64 Linux and
macOS, and WebAssembly: **lowering** (`lower.nox`) to an intermediate form
→ optimizer → machine code → Nox's own linker. On every other target:
**C backend** (`cgen*.nox`) → the target's C compiler. The
three points below that shaped the port (checking while emitting, bodies
re-run for inference, a second interpreter on the syntax tree) are gone:
the typed form sits between checking and both backends.

**Bootstrapping.** `sh bootstrap/build.sh` (`bootstrap\build.cmd` on
Windows) builds `bin/nox` from the checked-in C of the compiler
(`bootstrap/seed/`) with a C compiler alone, then from itself; systems
without a seed get one written by `bootstrap/seeds.nox` on a machine
where `nox` runs; stage 2 and stage 3 write identical C. The Python
compiler that started it all is archived as noxc (decided 2026-12-14:
nothing builds with it any more).

**Checks.** The test suite (among its cases, 737 programs with mistakes,
their error messages pinned in `tests/errors/`) runs on `bin/nox`; a census
of `NOX_GAPS=1 bin/nox check` over every `.nox` file of the repository finds
no "not supported yet" left (2026-12-11). C header constants are computed
with C's rules and agree with gcc on 3,058 constants of 37 system headers.

## Where it started: the Python compiler (2026-12-08)

**Size.** `noxc` was about 15,000 lines of Python: lexer and parser
(1,200), syntax tree (430), types and compile-time values (1,000), code
generation (7,700, in `codegen/`), C header import (1,000), formatter
(480), editor support (`ide.py`, `semantic.py`: 1,360), driver and
target queries (700), lint (120). The standard library is 9,400 lines of
Nox. Ported, the compiler would be roughly 35,000 to 45,000 lines of Nox:
Python is dense, and error handling and allocation are written out in
Nox.

**Pipeline.** Source → tokens (line by line) → syntax tree → lint
(warnings on the tree) → *code generation*, which type-checks and writes
C in the same walk, one procedure instance at a time from a work list
(monomorphization). Three things about that last step matter for the
port:

1. **Checking and emitting are one pass.** There's no typed intermediate
   form between the syntax tree and C. Every check, conversion and
   runtime safety test is decided while C text is being produced.
2. **Inference re-runs bodies.** A procedure whose locals have
   undecided types (`n := 40;`) is generated, its types settled, and
   generated again until nothing changes (`infer.py`, `infer_passes`).
3. **Compile time is a second interpreter on the syntax tree**
   (`comptime.py`), on Python values: unbounded `int`, `Fraction` for
   exact floats, tuples, and `StructVal`/`ArrayVal`/`UnionVal`. Code that
   might run at compile time is tried there first, and falls back to
   run-time code when the interpreter raises `NotComptime`.

**What it leans on in Python**, counted in the source, and what Nox has
for each:

| Python | Uses | In Nox |
|---|---|---|
| `isinstance` over dataclasses (70 node and type classes) | ~1,070 | unions of pointers and `switch`: fine, and exhaustive |
| exceptions (`CompileError`, `NotComptime`, `Cascade`) | ~180 | `Result` and `try`, with struct errors: fine, more verbose |
| f-strings building C text | ~690 | `w.print(f"...")` into a `Writer`: fine |
| dicts and sets | ~160 | `HashMap`: fine; **no `HashSet`, no string interning** |
| `lambda`, closures | 58 | procedure literals, closures that don't escape (decided 2026-12-08), context structs |
| `re` | 39 | **nothing**: hand-written scanning (lexer, C header parser, target queries) |
| `int` (unbounded), `Fraction` | everywhere in compile time | **nothing: no big integers, no rationals** |
| float `repr`, `float.hex` | C literals | **no exact float formatting** (`%g`-style only; no hex floats, no `f128` text) |
| `sorted` (stable) | 14 | `sort` isn't stable; the stable one is insertion sort |
| `subprocess`, `shutil.which`, `tempfile`, `hashlib` | driver | `std.process` (fine); **no program lookup on `PATH`, no temporary files, no strong hash** |
| `json` | grammar tables | `std.json` (fine), but see phase 0 |
| `argparse` | driver | **nothing**: a small argument parser |
| generators (`yield`) | 7 | iterators written by hand: fine |

**Probes** (programs written for this analysis): cyclic imports between
two files, recursive types through pointers across files
(`Expr := union { bin: *Node }`, `Node := struct { l: Expr, ... }`),
`Result` with a struct error carrying a message and a position, `try`
across them, and printing to stderr all work today.

**Speed.** A generated 12,000-line program compiled to C in 52 s, 43 s of
which was a quadratic check in the lint pass (`'x' is declared again`);
fixed, it takes 6 s, plus 4 s for gcc on the 44,000 lines of C. So the
Python compiler can build a 40,000-line Nox compiler in well under a
minute: fast enough to bootstrap with.

## The strategy

- **The Python compiler is stage 0.** It stays, frozen except for
  fixes, until the Nox compiler passes everything (since phase 5, frozen
  for good in `noxc/`). It builds stage 1
  (`noxc` in Nox). Stage 1 builds stage 2; stage 2 builds stage 3; stages
  2 and 3 must produce **identical C**. That fixpoint is "self-hosted".
- **The test suite is the specification.** Its 366 tests (language,
  library, errors, warnings, the book, the blog, the tour) run against
  either compiler. Anything the Python compiler does that the tests don't
  pin down is written down (phase 0) before it's reimplemented.
- **Port the front, redesign the middle.** The lexer, parser, syntax tree,
  formatter and lint translate almost line for line. Type checking does
  not: the Nox compiler checks into a **typed intermediate form** (every
  instance monomorphized, every conversion and safety check explicit,
  compile-time values folded), and a separate C backend prints it. That
  removes points 1 and 2 above (one pass, re-run bodies), and it's the
  form a machine-code backend will need later. Writing the same
  architecture twice to change it afterwards would cost more.
- **Freeze the language while porting.** Breaking changes are cheap now
  and expensive with two compilers. Phase 0 is the last window for them.

## Phase 0: settle the language and harden stage 0

What stage 1 will have to reproduce must be decided and written down.

- [x] Linear lint (the quadratic check above).
- [x] **Decisions** (below): `f128` compile-time floats implemented in
  stage 0 (`tests/lang/rules.nox` pins them).
- [x] **Write down what's implementation-defined today**, in
  the [language reference](language.md): the inference rules (what decides a local's type, in what
  order; when a literal adopts a type; peer types), the conversion rules
  as one table (value → optional, → union variant, → slice, numeric),
  method lookup order, the compile-time integer and float semantics, the
  layout rules (field order of plain structs), and the order in which
  errors are reported. Done: [language reference](language.md#precise-rules), pinned by
  `tests/lang/rules.nox`. Settled on the way: an untyped local's uses must
  agree on its type (Rust's rule), and `a? orelse b` takes the common type.
- [x] **A compiler-agnostic test runner**: `tests/run.py --compiler CMD`,
  so the same suite runs against stage 1. Error tests compare the first
  line of the message only, so wording can be improved without editing
  every test.
- [ ] **Hardening.** Writing the book found four bugs (inferred arrays
  compared to literals, packed `bool` fields, flushing `Allocating`,
  `BigEndian` bitcasts) and three gaps (literals into union variants,
  destructuring captures, `U.variant{ }`), all fixed. More will be found
  by writing the compiler in Nox; stage 0 gets each fix and its test
  first, so that both compilers agree.
- [x] **Grammar tables as Nox.** `noxc/grammar/*.json` (keywords,
  operators, types, the C backend's names) become a Nox module generated
  from the JSON, so stage 1 reads them as constants instead of parsing JSON
  at start-up. Done: `compiler/grammar.nox`, written by
  `tools/gen_grammar.py` (checked up to date by the tests); keywords,
  symbols and precedence levels are unions (`Keyword.@"while"`,
  `k.tag_name()`, `Keyword.parse(text)`), so stage 1 switches over them
  exhaustively. The lexer's regular expressions are left out: stage 1
  scans by hand. Writing it fixed two constants that lost their type
  (`X := "abc"&;` read as a `str`; a `*[]T` field set from `table&`).

### Decisions

1. **Compile-time integers stay unbounded** (`std.math.big` in phase 1).
2. **Compile-time floats become `f128` arithmetic**, rounded at each
   step, as in Zig. Done in stage 0: literals are rounded to `f128` when
   read, and each operation to its operands' type (`f128` when untyped).
3. **No `switch` expression.** A value chosen by a `switch` is written
   with the capture idiom: `x:; switch k { .a => x do { } .b => x do { x *= 2 } .c do { x = 0 } }`.
   Bare blocks (`{ ... }` as a statement, to scope a `defer` or a name)
   stay: they're unambiguous (literals start with `.{` or `T{`) and a
   label (`@name { }`) is just added to one.
4. **Errors in the compiler are values**: one `CompileError` struct
   (message, position, notes) carried by `Result`. The "try at compile
   time, else at run time" step becomes an explicit answer of the checker
   (a value is known, or it isn't) instead of a thrown `NotComptime`.

### Layout and code: zero cost, settled before the port

From the [performance comparison](../compare/performance.md). Layout rules are part of what stage 1
must reproduce, so they come first; the code-generation items go into
the new backend (phase 4) and, where cheap, into stage 0 first.

- [x] No type-based aliasing in the C compiler (`-fno-strict-aliasing`):
  pointer conversions were undefined behaviour in optimized C.
- [x] Union tags in the smallest unsigned integer (`u8` below 257
  variants) unless `union.tag(T)` says otherwise.
- [x] Niches: `?T` and unions store `null` or their tag in bit patterns
  the payload never uses (pointers' 0, `bool`'s 2 to 255, unused tag
  values, the spare bits of odd-width integers, any field's niche), except
  in fixed layouts (`packed`, `raw`, `tag(T)`). Settled: a slice's pointer
  is never null, as in Rust and Zig (an empty slice points to an aligned
  address), so `?*str` is 16 bytes; converting 0 to a pointer is an error
  or, at run time, a panic in checked builds; a union's
  other payloads go beside the largest payload's niche (Rust's rule).
- [x] Constants as C static initializers, `const` when nothing writes them
  (vtables in `.rodata`, so calls through them can be devirtualized;
  zero-filled statics in `.bss`). Settled: any global whose value is a C
  constant is set by C, whatever the order (`tests/lang/statics.nox`).
- [x] No code before `main` (decided 2026-12-12, as Zig, Rust and C):
  constants and `static`s need values known while compiling; there is no
  start-up function (nor a library constructor). The interpreter may put
  the address of a `static` in a global (`direct_writer(stdout, buffer
  mut&)`), so std's stdout writer is data. A cycle between globals is an
  error instead of a compiler crash. Tests: `tests/lang/static_addresses.nox`,
  `tests/errors/top_level_runtime_*.nox`, `static_runtime_value.nox`,
  `global_cycle.nox`. `nox check` and the editor report it too (the
  checker decides what is known: `Checker.known_global`).
- [x] Large parameters passed by pointer when the callee never writes them
  nor takes their address and no `*mut` argument could alias them. Done
  (`codegen/byref.py`, `tests/lang/byref.nox`): parameters over 16 bytes
  that the body never assigns nor takes a mutable address of; the caller
  passes the address of a local whose address it never takes, else of a
  copy; `f&` is a thunk taking the value.
- [x] `noalias` on pointer parameters (C's `restrict`), with an overlap
  check in checked builds. Slices take a `restrict` slice struct; `f&`
  goes through a thunk.
- [x] `builtin.unreachable()`: a panic in checked builds, an assumption in
  `fast`/`small`; `std.unreachable` and `std.assert` built on it.
- [x] Safety: alignment checks on every pointer conversion; freed memory
  poisoned with `0xAA` by `DebugAllocator`; `--sanitize` (AddressSanitizer
  and UBSan through the C compiler) for debug builds.
- [x] SIMD vector types: `Vec(N, T)` (GCC/Clang vector extensions
  underneath), operators item by item, masks, slices in and out,
  reductions.
- [x] Branch hints (`builtin.branch_hint(.cold)`, Zig's `@branchHint`),
  `proc.noinline(...)`; unchecked `+ - *` are plain C operations in fast
  builds, so loops using them vectorize.
- [x] `std.Error` holds no text: 12 bytes instead of 24. No `.message`
  or `Error.new`; `*str` payloads became `u32` positions or indexes;
  `describe()` on every library error union; your own failures go in
  your own union (which can hold `Error`).
- [x] Shortest float formatting: Ryu for `f32` and `f64`
  (`lib/builtin/ryu.nox`).

## Phase 1: the library a compiler needs

Each item is useful beyond the compiler, and each is tested on its own.

- [x] `std.math.big`: `BigInt` (add, sub, mul, divmod, shifts, bit
  operations, comparison, parse, format), for unbounded compile-time
  integers (decision 1).
- [x] Exact float text: shortest round-trip formatting (Ryu), hex floats
  (`{x#a}`), and `f128` arithmetic, parse and format (`__float128` and its
  library where the C compiler has it), for the compile-time floats of
  decision 2.
- [x] A stable `O(n log n)` sort (`sort.stable_sort_by`, merge sort).
- [x] `HashSet(T)` and a string interner (`StringPool`: one copy of each
  string, compared by address).
- [x] `ArenaAllocator.reset(.retain_capacity)`, and a measured look at
  allocator speed with tens of millions of small allocations.
- [x] `std.fs`: temporary files and directories; `std.process`: finding a
  program on the `PATH` (`find_program`), running one with its stdin,
  stdout and stderr captured, exit status.
- [x] `std.hash`: a strong 128-bit hash (or SHA-256) for build caches.
- [x] `std.ascii` (`is_digit`, `is_alpha`, `is_space`, `to_lower`, ...)
  and small scanning helpers, in place of regular expressions.
- [x] `std.cli`: parsing command-line options into a struct by
  reflection.
- [x] Buffered stderr writing with the same API as stdout.

## Phase 2: the front end in Nox

A port of `syntax/`, `format.py` and `lint.py`, in `compiler/` (the
future `noxc`), allocated from one arena per file.

- [x] Tokens, lexer (f-strings, raw strings, labels, positions). Done:
  `compiler/lexer.nox` (`tokenize(a, source)`: tokens pointing into the
  source and an arena, the first error as a `Diagnostic` with stage 0's
  message) and `compiler/nox.nox`, whose `nox tokens FILE...` prints
  what `bootstrap/tools/token_dump.py` prints for stage 0; the tests compare the two
  on every Nox file of the repository, error cases (tests/errors/lex_*)
  included. Keywords and symbols are found through tables built at
  compile time from the grammar's unions. Along the way: whitespace is
  space, tab and CR only (no Unicode spaces), a source that isn't UTF-8 is
  an error with a position, `\u{...}` must be a character, and the
  formatter writes `[2][4]u8` without a space.
- [x] Syntax tree as unions of pointers; parser with the same precedence
  table and error messages. Done: `compiler/ast.nox` (`Node {pos, kind}`,
  a union named after stage 0's classes, large kinds behind pointers,
  never changed once built) and `compiler/parser.nox` (`parse(a, source)`:
  the statements, or a `ParseError` with stage 0's message). `nox ast
  FILE...` prints the trees as bootstrap/tools/ast_dump.py does for stage 0, and
  tests/run.py compares the two on every Nox file of the repository;
  each parser message has a test in tests/errors/parse_*.nox.
- [x] Formatter and lint. Done: `compiler/fmt.nox` (`format(a, source)`:
  the text and its warnings, or a parse error, or `changed` when the
  layout would change the tree) and `compiler/lint.nox` (`lint(a, tree)`:
  unused imports and locals, locals declared again before use, found by
  a reflective walk over the tree that takes a closure). `nox fmt` and
  `nox lint` print what bootstrap/tools/fmt_dump.py and bootstrap/tools/lint_dump.py print
  for stage 0; tests/run.py compares them on every Nox file and, for the
  formatter, on three badly laid out copies of each.
- [x] **Milestone:** `nox fmt`, built by stage 0, formats every `.nox`
  file of the repository exactly as the Python formatter does (a
  differential test over the whole tree), and `nox ast` prints the same
  trees.

## Phase 3: semantic analysis into a typed form

The redesigned middle: the larger part of the work.

- [x] Types, interned (one value per distinct type, compared by
  address); layouts, sizes and alignments per target
  (`compiler/types.nox`, `compiler/target.nox`, from the table of known
  targets until phase 4 asks the C compiler).
- [x] Modules, imports (cycles included), scopes, `using`, `export`,
  extensions of builtin types (`compiler/modules.nox`,
  `compiler/decls.nox`; `nox decls` matches stage 0 on every file).
- [x] Checking of expressions and statements into the typed form:
  conversions, inference (as written down in phase 0), methods,
  generics and their memoization, guards and their explanations,
  reflection, f-strings, procedures written inside procedures
  (closures among them, checked where they are written). The typed form
  (`compiler/typed.nox`: a tree per procedure instance, conversions and
  method calls written out) and the checker (`compiler/check.nox` and
  its parts `check_stmt`, `check_convert`, `check_expr`, `check_flow`,
  `check_call`). Untyped locals get a placeholder type that their first
  concrete use binds, in one pass (stage 0 re-runs bodies). `nox exprs`
  prints the type of every expression; the tests compare it with stage
  0's (`bootstrap/tools/exprs_dump.py`): 127,858 of stage 0's 138,101 lines are
  covered, none differ. The compiler's own sources and the library check
  completely (but for the Windows-only `callconv(.winapi)` procedures);
  about 90 procedures of the tests still print `-- unsupported`, for
  phase 4.
- [x] The compile-time interpreter, on the typed form, with big integers
  and exact floats (`compiler/ctfloat.nox`), and memory as in Zig
  (decided 2026-12-08): pointers, slices, `x mut&` and `tag_name()` work
  at compile time, so whether code runs then depends on its values, not
  on its style (friction log 8). `compiler/ctrun.nox`: every local is a
  cell, a struct, tuple or array value holds a cell per item, a union
  value one for its payload; assigning copies.
- [x] Flow checks: initialization and `undefined`, unreachable code,
  returns on every path, lifetimes (the three certain cases), threads
  that use a local's address.
- [x] Errors and warnings with notes, every error of a file in `check`
  (a statement that fails is skipped, the names it declares are
  poisoned so nothing cascades).
- [x] **Milestone:** `nox check` gives the same errors and warnings as
  `noxc check` on the whole test suite (the error and warning tests
  first): all 407 `.nox` files of the repository agree (2026-12-09),
  106 of them with procedures still unchecked (`-- unsupported`, above).

## Phase 4: the C backend and the driver

- [x] The forms of the tests the checker doesn't handle yet (the
  `-- unsupported` lines of `nox exprs` and `nox check`), Windows'
  `callconv(.winapi)` among them; one compile-time evaluator and one
  value type for it (`decls.Value`, run by `ctrun.nox`; `decls.nox`
  keeps type expressions and guards and calls the checker for the rest).
- [x] C from the typed form: types and their layouts, procedures,
  runtime safety checks, error return traces, f-string procedures, the
  runtime prelude (then `noxc/runtime/prelude.c`, now `compiler/prelude.c`, embedded with
  `builtin.read_file`). Stage 1 builds itself, and the C it then writes
  for `compiler/nox.nox` is byte for byte the C that the stage 1 built
  by stage 0 writes.
- [x] Targets: querying the C compiler's macros for sizes and layouts,
  `--target`, `--cc`, MSYS2 lookup on Windows, emulators.
- [x] C header import: `cc -E`, then a C declaration parser (the Python
  version uses regular expressions; this one doesn't; done in phase 3,
  `compiler/cheader.nox`).
- [x] Commands: `build`, `run`, `test`, `check`, `c`, `fmt`, `audit`,
  `stack`; modes, libraries (`--lib`, `--shared`), extra C and assembly
  files, emulators.
- [x] **Milestone:** stage 1 passes the full test suite
  (`python3 tests/run.py --compiler <stage 1>`: 521 of 521).

## Phase 5: self-hosted

- [x] Stage 1 builds stage 2, stage 2 builds stage 3, and stages 2 and 3
  produce identical C (2026-12-10: 11 MB of C for `compiler/nox.nox`).
- [x] The test suite runs on the Nox compiler by default: `tests/run.py`
  builds `bin/nox` from `compiler/nox.nox` when `compiler/` or `lib/`
  changed, then tests it (513 of 513, 2026-12-10). The Python compiler
  moved to `noxc/`, frozen (decided 2026-12-10: new language
  features go into `compiler/` only), with its own copies of the grammar
  and the C runtime; the comparisons with it moved to
  `bootstrap/check.py` (retired the same day, with the dump commands, once
  the port was done). The grammar's JSON is in `grammar/`, the C
  runtime in `compiler/prelude.c`. The compiler finds `lib/` from its own
  executable (`std.os.exe_path`), so it works from any folder.
- [x] The generated C of the compiler checked in, one file per system
  (`bootstrap/seed/x86_64-linux.c`, `x86_64-windows.c`; decided
  2026-12-10), so that building Nox needs only a C compiler;
  `sh bootstrap/build.sh` (`bootstrap\build.cmd`) builds `bin/nox` from
  the seed with a C compiler alone and then from itself
  (a system without a seed gets one from `bootstrap/seeds.nox`)
  ([`bootstrap/README.md`](../../bootstrap/README.md)).
- [x] Editor support (`ide.py`, `semantic.py`, `lsp.py`) ported on top of
  phase 3: `nox lsp` (`compiler/names.nox`, `ide.nox`, `lsp.nox`; the
  check it shares with `nox check` is `compiler/diagnose.nox`, and the
  checker notes what each name stands for, `check.NameNote`). The VS
  Code extension starts `bin/nox lsp`; `tests/ide/check.nox` drives it
  over JSON-RPC.
- [x] No Python in the work on Nox (2026-12-13): the test suite is
  `tests/run.nox` (the same cases as `tests/run.py`, run in parallel),
  the tools of `tools/` (grammar, editors, Ryu tables, wide-integer cases,
  Linux call numbers, SVD to chip packages, the Windows check) and the
  language server's checks are Nox programs that write the same files
  as their Python versions did, the seeds are written by
  `bootstrap/seeds.nox`, the playground loop is `playground/play.nox`,
  and the TLS test certificates come from OpenSSL scripts. Python is
  left only for gdb's
  pretty printers (`lib/gdb/nox-gdb.py`: gdb's extension language).

## After self-hosting

- A machine-code backend from the typed form: x86-64 Linux first (ELF,
  System V calls), then AArch64, Windows (PE/COFF); debug info; the C
  backend stays for other targets. Decided 2026-12-12: it becomes the
  default for `-O debug` and `-O safe` on the targets it supports once
  the suite passes there and its code is fast and debuggable (after
  stages 3 and 4, decided once stage 2 passed; on 2026-12-13, `-O safe`
  to wait for a native optimizer), while C builds `-O fast`
  and `-O small` (and stays the backend for every other target);
  programs are linked by the system linker until the no-libc stage, then
  by Nox's own. Stages:
  - [x] Stage 1 (2026-12-12): the intermediate form, an x86-64 core and
    ELF objects; `--backend native` builds a program hybrid, each
    procedure the lowering handles in machine code and the others in C,
    linked together. The suite passes that way
    (`tests/run.py --backend native`), and the compiler built so writes
    the same C.
  - [x] Stage 2 (2026-12-12): everything the typed form has (unions,
    optionals, `switch`, `defer`, closures, f-strings, 128-bit integers,
    `f16` to `f128`, vectors, packed structs and registers, `noalias`
    checks, `linksection`...). Every procedure of the suite is machine
    code, and so is every procedure of the compiler, which then writes
    the same C. Still C: the runtime, the globals' data, the pieces of
    f-strings and `main`'s start-up; and a program that asks
    `builtin.stack_need` is built again all in C (stage 3).
  - [x] Stage 3 (2026-12-12 and 13): SSA and linear scan (the
    per-procedure cache moved to incremental compilation, below);
    `builtin.stack_need` and `nox stack` from the native frames. Built
    2026-12-12: values in registers by linear scan, constants and
    addresses folded into instructions, compares fused with their
    branches; the compiler built natively runs as fast as its gcc `-O0`
    build (4.1 s to write its own C, was 25 s). A cache of preprocessed
    C headers in the user's cache folder (hello world builds in 0.19 s,
    was 0.46 s), and the compiler's own hot spots fixed: building the
    compiler natively takes 3.7 s (was 6.1 s), and the suite 2 minutes
    (was 3.5). Then f-strings' procedures as machine code, and C
    prototypes only for what the C names: the C left for the compiler
    went from 3.4 MB to 0.49 MB, and its native debug build takes 2.2 s
    (26 s through C). Then builds go on from the check they start with
    instead of loading and checking the program again: 1.7 s, and
    `nox c compiler/nox.nox` 1.1 s (was 1.7 s). The object of the C that
    stays is kept in the cache: 1.5 s, hello world 0.09 s. Last,
    `nox stack --backend native` and a native build that asks
    `builtin.stack_need` count the machine code's own frames and calls
    (such a program was built again all in C). Locals stay in their
    stack slots, as gcc `-O0` keeps them.
  - [x] Stage 4: DWARF (2026-12-13). A debug build's machine code
    names its Nox lines (`break main.nox:12`, `next`, `step`, `bt` with
    file and line) and its procedures' parameters and locals (`info
    locals`, `print`, arguments in `bt`, `finish`'s value), with the C
    backend's types, so lib/gdb/nox-gdb.py shows them as Nox writes them;
    `tests/debug/` checks it under gdb. The compiler's native debug build
    takes 1.65 s with it (1.55 s without).
  - [x] The default for `-O debug` on x86-64 Linux (2026-12-13), as
    decided; `--backend c` builds through C. `-O safe` keeps C (at
    `-O3`) until native code comes close to it (decided 2026-12-13):
    native code runs like gcc's `-O0`, so the compiler built natively in
    safe mode writes its C in 2.9 s against 1.1 s, and a sha256 of
    200 MB takes 6.8 s against 0.66 s.
  - [x] Multiway branches (2026-12-13): a `switch` whose patterns are
    numbers known while compiling (values, ranges, a union's variants)
    no longer tests them one by one. Both backends work out which arm
    takes each value (`compiler/cases.nox`); C writes a C `switch`
    (gcc makes its jump tables, even at `-O0`), and native code tests
    that halve the values, down to runs of close values, each a jump
    table, or a value or a range tested. Lua 5.4 translated by
    `nox translate-c` (its interpreter switches over 83 opcodes and one
    far value, a `goto` into the switch) runs 1.2 to 2.8 times faster in
    a native debug build (fib 0.59 s to 0.21 s), now about as fast as
    its debug build through C, and 1.8 to 3.7 times slower than gcc
    `-O0` on Lua's C: the translation's checks and helpers.
  - [ ] A native optimizer, for `-O safe`: locals promoted to values
    (`opt.nox`), then the usual passes (inlining, constants, dead code,
    register hints), until its code comes close to C's at `-O3`.
    - [x] x86-64 (2026-12-22): `--backend native` with an optimized mode,
      and the default for `-O safe` on x86-64 Linux, as decided.
      The compiler built so takes 7 s on four cores (45 to 75 s through
      gcc). Of nine programs, two run faster than gcc's (words, matmul),
      four level (json, inflate, sort, regex), sha256 is 5% slower, text
      formatting a quarter, and a recursive Fibonacci far slower (gcc
      folds most of its calls together). Loops over arrays use vectors as
      gcc's do (fill, xor, `y[i] += a * x[i]`), with bounds checks too,
      which keep gcc from it.
    - [x] Windows and AArch64 with the same passes and registers
      (2026-12-22), and `-O safe`'s default on x86-64 Windows, as decided.
    - [x] An optimized build that keeps the procedures an edit didn't
      change, as debug builds do (2026-12-22).
    - [x] `-O small` and `-O fast` on x86-64 as good as through C
      (2026-12-22): what nothing reads isn't written, blocks that end
      alike share their end, shorter instructions. `-O fast` is built so by
      default on x86-64, as decided, and `-O small` since 2026-12-24, when
      its programs were as small as through C on average.
    - [x] `-O safe` and `-O fast` so by default on AArch64 Linux and macOS
      too, as decided (2026-12-23), and `-O small` (2026-12-24).
  - [x] Stage 5: no libc, with an own linker (2026-12-13). What
    native code leaves to procedures (128-bit
    division, `f128`, `f16` and `f80` conversions, `%` of floats) is Nox
    code, `lib/std/start/compiler_rt_64.nox`, compiled into the native
    builds that use it and bit for bit what libgcc, the C library and the
    x87 give, so native code needs neither libgcc nor libm. On the way:
    `%` of `f128` went through `long double` at run time in both backends,
    losing bits; it is exact now, as it was while compiling. The failed
    checks' messages, a panic without std, string equality and copies of
    parts that may overlap are Nox code or instructions too
    (`lib/std/start/runtime.nox`); `nox stack` follows them. So are the
    error return trace and `builtin.call_stack` (frame pointers instead
    of libgcc's unwinder) with `builtin.proc_name` (a table in the
    object). The globals and the objects constants point to are the
    object's data now, laid out as C lays them out (the C file only
    declares them), and `==` of structs, unions and optionals and the
    procedures of a `Format` of a string or value are machine code: the
    compiler's own C file keeps only `main` and its two helpers, besides
    the types its debug information describes. Linux system calls are
    `std.os.linux.syscall(number, (args...))`, inline assembly for each
    CPU (until 2026-12-13 the intrinsic `builtin.syscall`, from before
    Nox had inline assembly), in both backends and on every
    Linux CPU (x86-64, x86, AArch64, Arm and RISC-V checked under QEMU).
    On it, `std.os.linux` (`lib/std/os/linux.nox`): each CPU's call
    numbers (`lib/std/os/linux_syscalls.nox`, written by
    `tools/gen_linux_syscalls.nox` from the kernel's headers), its
    constants and structures, a procedure per call; std's files,
    directories (`getdents64`), `stat` (`statx`), processes (`clone` and
    `execve`, with its own `PATH` search), pipes, sockets, `poll`,
    clocks, sleeping, random bytes, io_uring, fiber stacks and guard
    pages make no C library calls on Linux now (the page size is the
    kernel's, from the auxiliary vector on AArch64). Still the C
    library's there: the environment, `exit`, threads and fiber
    switches, and `memcpy` and its kin.
    Decided for the rest (2026-12-13): a program links the C library only
    when it uses C (a C header, `extern` C functions, C files or `-l`
    libraries), std then making its threads with it; host names resolve
    with std's own reader of `/etc/hosts` and DNS (`getaddrinfo` when the
    C library is linked); the heap is a new `std.heap.allocator`, std's
    own on `mmap`, `c_allocator` staying `malloc`. That heap is built
    (2026-12-13): blocks of 16 bytes to 64 KiB in powers of two, cut from
    64 KiB slabs held by 64 locked slots that threads spread over (Zig's
    `SmpAllocator`), plus a cache per thread of up to 32 blocks of each
    size to 4 KiB, emptied when a thread ends; larger blocks are whole
    pages from `mmap`, `mremap` when they grow, and up to 32 MiB of freed
    ones are kept for reuse. It allocates and frees a small block in
    about 4.5 ns against `malloc`'s 7.5 ns, keeps up with it from 8
    threads, and the compiler runs as fast on it. std, the compiler, the
    examples and the tests use it; `c_allocator` stays for programs that
    share memory with C and for sanitizer runs, which see only `malloc`.
    It works on Windows (`VirtualAlloc`), macOS and the BSDs (`mmap`),
    and WebAssembly (its pages); a target without an OS has no heap:
    asking for it there is a compile error that names
    `FixedBufferAllocator`. `std.math` is Nox code too (2026-12-13),
    ported from musl 1.2.6 (FreeBSD's msun for the trigonometric
    functions, `cbrt`, `expm1` and `log10`; Arm's optimized-routines for
    `exp`, `exp2`, `pow`, `log` and `log2`): musl's results bit for bit,
    checked on 24 million inputs in every build mode on x86-64, x86,
    AArch64, Arm and RISC-V (`tests/std/math.nox` keeps a sample), and
    about as fast as glibc's. The square root is a new `builtin.sqrt`,
    the processor's instruction, worked out while compiling when its
    argument is known. For the same floats everywhere, the C compiler no
    longer fuses a multiply and an add (`-ffp-contract=off`: AArch64 gave
    results 1 or 2 ulp off) and 32-bit x86 computes with SSE2, not the
    x87. On the way: a literal `-0.0` was `+0.0` in both backends (the
    compiler's floats had no signed zero). std's own resolver of host
    names is built (2026-12-13), `std.os.resolver`, after musl's: the
    hosts file, then the DNS servers of `/etc/resolv.conf` (its
    `nameserver`, `search` and `options` lines, with the C libraries'
    defaults), asked over UDP for the IPv4 and IPv6 addresses at once
    and again over TCP when an answer comes cut short, the addresses
    sorted as RFC 6724 says (those with a route first, IPv6 before IPv4;
    IPv4 alone keeps the order DNS round robin gives). `net.resolve`
    uses it on Linux once a program doesn't link the C library;
    `tests/std/resolver.nox` asks a small DNS server of its own on 5
    CPUs. Linux programs that use no C are built without the C library
    (2026-12-13, x86-64): the check decides (a C header, an `extern` C
    function, C files, `-l` libraries or the sanitizers link it,
    `NOX_LIBC=1` too; `builtin.target.libc` tells a program), and such a
    program is one static file (hello world 20 KB at `-O fast`). std's
    own start-up code (`lib/std/start/linux.nox`, `_start` in assembly)
    keeps the environment and the auxiliary vector, makes each thread's
    thread-local data, puts in the crash handler and runs what std asks
    at the end (`lib/std/os/linux_process.nox`); threads are `clone` with
    futexes for `Mutex` and `Condition`, fibers switch with std's own
    assembly, the C compiler's own calls (`memcpy` and its kin) are in the
    prelude, and `builtin.call_stack` in C builds walks the stack with
    libgcc's unwinder, which finds the tables through the prelude's
    `_dl_find_object` and `dl_iterate_phdr`. Float text needs no C
    library on any target now: `f80` and `f128` print and parse in Nox
    (`lib/builtin/wide.nox`: the shortest digits with big integers and
    Ryu's choice among equally short ones, exact digits for a
    precision), as glibc and libquadmath do on 1.4 million checks, so
    libquadmath isn't linked any more; `{x#a}` of an `f80` is `0x1.` and
    its bits as for the other floats (glibc wrote `0x8p-3`), an `f128`
    100 is `100.0` (`1e+02` before), and an `f16` prints its own shortest
    digits (`0.1`; 65504 as `65500.0`, as NumPy). On the way: a native
    bitcast of a packed struct to an integer kept the spare bits of its
    last byte, and without the C library the C backend's `%` of two NaNs
    kept the signaling one's payload (compiler-rt's rule now) and had no
    `fmodl` (the x87's `fprem` now). Last, nox writes such a program's
    executable itself: nothing of it is left in C (`main` and the test
    runner are machine code, with `runtime.nox`'s `start_args` and
    `test_start`), its own assembler (`compiler/asm.nox`: the AT&T
    syntax of `builtin.assemble` and std's start-up code, into the bytes
    GNU as makes, checked on about 200 instruction forms, data,
    relocations, symbols and unwind tables in `tests/compiler/asm.nox`)
    turns the start-up code into an object, and its own static linker
    (`compiler/link.nox`) joins it with the machine code into one ELF
    file. So a debug build of a program that uses no C on x86-64 Linux
    needs no C compiler or linker at all: hello world builds in 0.08 s
    into 56 KB (0.09 s and 93 KB through gcc's link, which `NOX_LINK=cc`
    asks for), and the suite runs on a machine without one, skipping
    only the cases that use C (818 pass, 23 skipped). The table
    `builtin.stack_need` reads is filled in the object from the machine
    frames, and the machine code's debug information defines its types
    itself, as the C defines them (structs, packed fields as bit fields,
    tagged unions with their tags' names, optionals, arrays), so gdb
    shows its values with no C file.
  - [ ] More programs built without a C compiler: assembly files given
    on the command line through `asm.nox`; `extern` procedures that the
    program's own assembly defines, and the linker's `__start_` and
    `__stop_` symbols of a section, not counted as using C; the address
    of a field of a packed struct inside a byte in machine code (two
    procedures of the suite stay C for it).
  - [ ] Stage 6: AArch64 and Windows. Windows on x86-64 is built
    (2026-12-20): Windows' calling convention, COFF objects with their
    unwinding tables (`.pdata`, `.xdata`) and DWARF for gdb, MinGW's gcc
    linking; the default there, as on Linux (the
    compiler's debug build for Windows: 8.5 s, 32 s through C). AArch64
    Linux is built (2026-12-20): AAPCS64, its relocations and call frame
    rules, run under `qemu-aarch64` by the suite; the default
    there (the compiler's debug build for it: 2.7 s, 12.6 s
    through C). macOS on AArch64 is built (2026-12-21): Apple's variant
    of the calling convention, Mach-O objects with compact unwinding
    entries; the default there. Inline assembly
    becomes AArch64 machine code too (2026-12-22). Left: debug
    information in Mach-O objects, and Windows and macOS programs linked
    without asking a C compiler how.
- No libc on hosted targets (decided 2026-12-12; done for Linux, stage 5
  above, and for WASI), with the native backend: a system layer that calls
  Linux syscalls directly and Win32 (kernel32/ntdll) on Windows, as Zig and
  Go do. `libc.nox` stays a layer a target or program can choose: macOS and
  OpenBSD keep libc, and programs that link C libraries use it. What it
  brings: the same output on every OS (no UCRT vs glibc quirks such as `%a`
  padding), smaller static binaries, and no C toolchain to cross-compile.
- A build system in Nox (Zig's `build.zig`), once the native backend
  links programs, so its steps build on the compile cache and incremental
  units (decided 2026-12-12).
- Targets without an OS or C library, and small memory (decided
  2026-12-11: the target sets up the defaults, an override only changes
  them):
  - [x] Stage 1, runtime and targets: `ARCH-freestanding` targets,
    `--cpu`, `--cflag`, `-T`; a prelude without the C library and no C
    `main` (`nox_start`); Cortex-M start-up; panics trap by default;
    `static.thread` a plain static; `u128` as `_BitInt(128)` where C has no
    `__int128`; tests/freestanding/ on QEMU.
  - [x] Stage 2, a freestanding core of `std` (2026-12-12): `std.panic`
    and failed checks through the program's handler, declared once in the
    root module (`export { options }`, `options := std.Options{ .panic =
    ... }`, read through `import("root")`), so pure modules never reach
    the OS; `libc.nox` as a system layer the target picks (each name a
    compile error without an OS); `print` a compile error without a
    console unless `options.console` names one; float printing without
    `snprintf` (Ryu on 32-bit too; formats with a precision rounded
    exactly from the stored value, with big-integer arithmetic) and
    parsing without `strtod` (exact, after Go's decimal conversion).
  - [x] Stage 3, small memory (2026-12-12): `print` and the
    default panic without every OS operation (a writer straight to the
    file, not the `Stream` vtable: hello `-O small` 21 KB to 6.5 KB);
    check messages without `snprintf` (`index 4, length 4` on a chip
    too); constants computed by procedures stored as data (in flash, not
    copied to RAM); `linksection(name)` on globals and
    `proc.linksection(name)`; `builtin.target.cpu`; interrupt handlers
    in `options.interrupts` (the Cortex-M vector table built in Nox at
    compile time, a misspelled name a compile error); the chip's own interrupts from a
    chip package the root exports as `chip`, written from SVD by
    `tools/svd2nox.nox`; the linker script written from the chip
    package's memory or `options.memory` when `-T` names none; a
    flash and RAM line after each build for a chip and `nox size` (what
    takes the room, by procedure and global); string literals kept in
    flash. Buffer sizes stay the library's (dropped 2026-12-12: a chip
    prints through a 256-byte buffer on the stack, so there's nothing to
    tune); typed registers in chip packages (each peripheral a pointer
    to a struct of its registers, fields in packed structs, read and
    written whole through volatile pointers); `options.checks = .trap`
    for safe builds without the checks' text (decided 2026-12-12: the
    message and location stay the default).
  - [x] The helpers the C compiler calls on a chip, in Nox (decided
    2026-12-12: shipped like Zig's compiler-rt, not left to the
    toolchain; floats 2026-12-13): integer division, multiplication and
    shifts, and `f32`/`f64` arithmetic, comparisons and conversions with
    `f16` ones, under Arm's run-time ABI names and RISC-V's libgcc names,
    where the target's GCC and its libgcc aren't installed (Clang alone);
    on Arm the half-float conversions always, as libgcc names them
    differently. Chip builds keep only what the program reaches
    (`-ffunction-sections`, `--gc-sections`): an empty Cortex-M program
    went from 1.1 KB (2.1 KB with Clang alone) to 0.4 KB.
- WebAssembly and GPUs (planned 2026-12-12; steps 1 to 3 done
  2026-12-12). In this order:
  1. Done: `wasm32-wasi` through C. Threads, processes, sockets and
     `Stream.Evented` are compile errors on WASI (`os.has_processes`,
     `thread.has_threads`, ...), a `Stream` answers `.unsupported` for
     them; `f16` everywhere (its 16 bits where the C compiler has no
     `_Float16`); vector alignment from the target; files, clocks and
     random numbers through wasi-libc. The suite runs examples/,
     tests/lang and tests/std under wasmtime (`// needs:` skips what WASI
     lacks).
  2. Done: a browser target, `wasm32-freestanding` through C:
     `heap.wasm_allocator` (`memory.grow`), the host's console, clock and
     random numbers, host functions as `extern "env" f: proc(...)` (the
     string names the import module, as in Zig) and exports as
     `extern f := proc`, and `lib/js/nox.js`, which loads a module in a
     page or under node (`nox run`); `hello` is 3.2 KB with `-O small`
     (decided 2026-12-12). tests/wasm runs under node.
  3. Done: GPUs from the host through C header import, no language
     change: `examples/gpu/compute.nox` runs a WGSL compute shader
     through WebGPU (wgpu-native); Vulkan's header works the same way.
     Header import gained the program's `--cflag`s (`-I`), `static const`
     numbers, function-like macros inside constants, and `uint64_t`,
     `size_t`, ... as Nox's own types (decided 2026-12-12, as in Zig).
  4. A direct Wasm emitter on the x86-64 backend's IR (no clang or
     wasi-sdk needed), and a WASI system layer without libc. Done
     (2026-12-24): `wasm32-freestanding`, optimized too
     (`compiler/wasm.nox`, `compiler/opt_wasm.nox`,
     `compiler/link_wasm.nox`; a page of `ui`'s is built in 0.2 s, not
     1.1, or with `-O small` 4.9, and in 0.05 s after an edit), and
     (2026-12-26) `wasm32-wasi` with `lib/std/os/wasi.nox` in the C
     library's place, for a program that uses no C. Left: vectors
     (`simd128`).
  5. Compute kernels in Nox. The first part is done (2026-12-21):
     `proc.kernel(64)`, `static.group` and `builtin.gpu`, written as WGSL
     by `compiler/wgsl.nox`, so the same kernel runs in a page and on
     Vulkan, Metal and Direct3D 12 (decided: WGSL and not PTX or SPIR-V,
     a kernel's parameters as its bindings, checks that report to the
     program in debug and safe builds), and unions with payloads, `try`,
     `defer` and labels in them (2026-12-22), and textures behind a
     pointer, `photo: *gpu.Texture2d(f32)` (2026-12-22), and vertex and
     fragment shaders, `proc.vertex(...)` and `proc.fragment(...)`
     (2026-12-22; decided: a field of type `gpu.Position` says where the
     corner lands, and each has its own bindings), and subgroups and the
     frames of a page's video (2026-12-22).
- Incremental compilation, a project of its own (decided 2026-12-13,
  when a per-procedure cache of machine code would have saved at most
  0.6 s of the compiler's 1.7 s native build): an edit redoes only what
  it touches, checking included (what each declaration depends on, as
  Zig tracks it), with the machine code of unchanged procedures kept;
  and old cache entries removed. Built since: the cache keeps what a
  check found of each module and the machine code of each procedure, and
  a build does again only what an edit changed ([internals](internals.md),
  "Reused between builds").

## Still open, not blocking self-hosting

- **Inline assembly**: added 2026-12-13 (the person's decision, after
  the kernel showcase made a call into a `.s` file for each `in`, `out`
  and `mov %cr3`): `builtin.assemble(text, inputs, Outputs, changes)`
  inside a procedure, checked and written as GCC's extended `asm` for
  every processor C reaches (x86-64, x86, AArch64, Arm, RISC-V; run under
  QEMU). The native code generator assembles it itself on x86-64 (the
  same day), and `builtin.syscall` became library code,
  `std.os.linux.syscall` (the text of each CPU); the prelude keeps its
  `nox_syscall` for its own calls.
- **Windows, for real**: the test suite passes on Windows (2026-12-10);
  since 2026-12-11 no test of `tests/std` skips there (processes through
  `cmd`, temporary files, a canceled pipe read with `Threaded`). Since
  2026-12-12 `Evented` waits for pipes there too (looked at every 5 ms);
  regular files are still read in place on Windows.
- **`Stream`**: done 2026-12-12: `Evented` on kqueue (macOS, FreeBSD;
  tested on Linux through libkqueue, not yet on those systems), regular
  files read in place there; a stack per task sized from `nox stack`'s
  worst case for the procedure it runs, plus 64 KiB for the C library
  (`builtin.stack_need`; no API, decided 2026-12-11), 256 KiB where it
  isn't known. Also done 2026-12-12:
  `Evented` on io_uring (Linux 5.11+: reads, regular files' too, receives,
  accepts and datagrams completed by the kernel; a cancel is an
  `ASYNC_CANCEL`) and on an I/O completion port (Windows sockets:
  `WSARecv`, `WSARecvFrom`, `AcceptEx`; a cancel is `CancelIoEx`), `poll`
  kept as the fallback (`.{ .completions = false }`), and no more limit of
  64 sockets in one `poll`. Done 2026-12-11: fiber stacks mapped
  with a guard page (POSIX; Windows fibers have one), an overflow
  reported as one; the "purple call" warnings (compiler/purple.nox: in
  code taking a `Stream`, a call that blocks the thread, inferred from a
  short list of C functions that wait; a lock held across a wait;
  `Stream.blocking()`), which found `process.run` joining threads that
  used an `Evented` stream (a deadlock; now tasks of the Stream).
  Done 2026-12-13 (the release audit's find): where the system has no
  room for another stack (about 32,000 on Linux: each stack and its guard
  page take two of the 65,530 mappings `vm.max_map_count` allows),
  `async` runs the task in place and `concur` fails with
  `.system_resources` (`async` panicked); a finished fiber keeps its
  stack for the next task (up to 1,024): starting one costs 0.1 to 0.3 µs
  instead of 3 to 5 µs. Decided 2026-12-13: the guard pages and that cap
  stay for the release (Linux users can raise `vm.max_map_count`); more
  tasks at once would need stacks without a guard page each and a stack
  check in the code instead, looked at again after the release if a real
  program needs it.
- **Safety**: shrink the uncaught list of the [safety catalogue](safety.md) (section 6 has
  the plan per hole: `nox audit` listing every unsafe site (done),
  "free makes it undefined" across procedures (done), a worst-case stack
  report for embedded targets (`nox stack`, done), one-step lifetimes
  through calls (done); the load check was dropped; no `unsafe` blocks,
  decided 2026-12-09). Done 2026-12-11: the narrow thread hand-off rule
  (C13), `extern` checked against imported headers (C14),
  `std.mem.from_bytes`/`view_bytes`, `DebugAllocator`'s `.reuse = false`
  and `.guard_pages` and its marks for ASan and Valgrind; no
  generation-check mode and no `[*]T` lint (decided). U11 lints
  (`volatile` made plain, Dekker's store-then-load) and per-file checks
  in `fast` (U12: `builtin.set_runtime_safety(true);` at a file's top
  level) and alloc/free stack traces in `DebugAllocator` (procedure
  names from `builtin.call_stack` and `builtin.proc_name`) done
  2026-12-12.
- **Language, later**: a way for a type of one's own to say which values
  it never holds (Ada's range subtypes, Rust's pattern types `u32 is
  1..`), so the compiler gives them to null: `NonZero`, `NonMax` and
  `NonNan` would then be library code; after the audits (decided
  2026-12-12). Sentinel-terminated arrays and slices (`[N]T` and `*[]T`
  with a sentinel) are left out for now (decided 2026-12-12): only the
  pointer, `Ended(T, s)`, exists.
  Done 2026-12-12: `Ended(T, s)` (a pointer to items ending with `s`;
  `c.str` is `Ended(u8, 0)`, a string literal converts to it) and the niche
  types `NonZero(T)`, `NonMax(T)`, `NonNan(T)`; what they do beyond being
  types (`len`, `items`, `within`, `new`, `get`) is Nox code in
  `lib/builtin.nox`.
  Done 2026-12-11: `f.offset` (offset-of), `builtin.compile_log`,
  `json.write_pretty`, `std.json` streaming (`json.read` from a reader,
  `json.Scanner` a token or a value at a time, `json.WriteStream`), `struct.opaque` (no braces: only pointers to it;
  C's declared-only structs), `union.open(T)` (non-exhaustive: every
  value of `T`, some named; `switch` needs `else`).

- **Audits, later** (asked 2026-12-12):
  - The compiler's magic that could be library code: what the compiler
    knows that Nox code could do (as `Vec`'s `sum` and `Ended`'s `len`
    already are).
  - What the C backend shaped. The features whose form comes from
    compiling to C, to revisit once Nox has its own backend:
    - `Ended(T, s)` is a pointer kind the compiler knows rather than
      library code, so that C sees a `T *`. This is C's calling
      convention, not the C backend: a one-field struct doesn't always
      travel like its field (32-bit x86 Linux returns it through memory,
      a pointer in EAX), so a library struct would need Rust's
      `#[repr(transparent)]`. The route to take instead (2026-12-12): a
      type procedure returning a distinct type, an existing type's
      representation under a new name with methods of its own (Odin's
      `distinct`; spelling open): `Ended := proc(T: type, s: T) -> type {
      return distinct [*]T; }`. `NonZero`, `NonMax` and `NonNan` need the
      values a type never holds too ("Language, later" above; for example
      `T.except(0)`). Still the compiler's: a string literal converting
      to `c.str` with its 0 stored after it, and `Ended` converting to
      `[*]T` by itself. Aim (asked 2026-12-12): one design that makes
      distinct types, the constraints on their values (values never held,
      ranges, predicates) and the conversions they allow come out
      naturally together. A first idea: a new type is a representation
      plus a promise, and its conversions follow from the promise (to the
      base type by itself when every value is one; from it by `X.from`,
      checked where it can be; a constant wherever `X.from` succeeds at
      compile time, which would cover the literal to `c.str`).
    - Every string literal had a 0 after its bytes, a side effect of how
      strings were stored in C, not a rule: only a literal converted to
      `c.str` is promised one. Fixed 2026-12-12: the others are stored
      without it (a suite run under AddressSanitizer found no code that
      read past a literal's end).
    - Types that depend on the C compiler of the target: `u128` (GCC has
      `_BitInt` only on IA-32, x86-64 and AArch64, so 32-bit ARM has no
      128-bit type with GCC; Clang has it everywhere) and `f16` (Clang 18
      has no `_Float16` on wasm32). Fix: a 128-bit type of two halves in
      the prelude where C has none; `f16` kept as its 16 bits and computed
      in `f32` (WebAssembly step 1). `f16` done 2026-12-12: its 16 bits
      where C has no `_Float16`, and every operation rounded to `f16`,
      with `_Float16` too (x86 had compared `a + b` unrounded). `u128`
      done 2026-12-12: where the C compiler has no 128-bit integer, `u128`
      and `i128` are two 64-bit halves (prelude.c, `NOX_SOFT_128` forces
      them anywhere) and the generated C writes every operation on them
      as the prelude's, so they exist on every target; tested with
      `gcc -m32` and against values computed separately (tools/gen_wide_test.nox),
      and the whole suite passes with the halves forced on x86-64.
    - A debugger shows the C: procedures as `f_<name>`, locals with a `_N`
      suffix, slices and optionals as C structs; only the lines are Nox's
      (`#line`). Fix: plainer C names, gdb pretty printers for slices,
      optionals and unions (Rust and Zig ship them with LLVM too); dotted
      Nox names wait for the native backend's debug info. Fixed
      2026-12-12: locals and parameters keep their Nox names in C, a
      union's tag is a C enum of its variant names, debug builds point
      gdb at `lib/gdb/nox-gdb.py` (strings, slices, arrays, optionals,
      unions and tuples printed the Nox way; `f_` dropped from frame
      names), and the self-hosted compiler writes the `#line` lines
      again (only stage 0 had them, so gdb had been stepping through the
      C since self-hosting).
    - `nox stack` needed GCC 10 or later (`-fcallgraph-info=su`). Fixed
      2026-12-12: the calls are read from the generated C after the
      preprocessor (`cc -E -C`), the frames from `-fstack-usage` (gcc and
      Clang; for Clang on x86-64 the return address and a leaf's 128-byte
      red zone are added). A self-call the C compiler made a loop now
      counts as recursion, as written.
    - While C builds `fast` and `small`, a feature C can't express needs a
      C form too. Guaranteed tail calls are the likely one: Clang has
      `musttail` since 13, GCC since 15.
    - The order of a call's arguments: C leaves it open, so
      `f(a(), b(), c())` ran `c`, `b`, `a` with GCC and `a`, `b`, `c` with
      Clang (found 2026-12-12). Fixed 2026-12-12: the language promises
      left to right (language.md, "Order of evaluation"), and the C backend
      puts operands with side effects in temporaries, in order.

## Done so far

- **Language:** declarations by `:`, `=>` and `orelse` on four kinds of
  expressions, unions with exhaustive `switch` (ranges, labeled `continue`),
  `undefined` tracked as a state (`drop` ends with `this* = undefined;`),
  three lifetime checks, distinct C types, struct layouts (`ordered`,
  `packed`, `align`), wrapping/saturating/checked arithmetic by name, build
  modes and runtime safety, error return traces, atomics, `volatile`,
  thread-local statics; compile time: procedures run by the compiler on
  structs, arrays, optionals and results, types as values, generics with
  `with`, guards and predicates explained at the caller, reflection
  (`f.get`, `f.set`, `f.default`), f-strings as `Format` values formatted
  by Nox code.
- **C:** calling and exporting C functions, variadic calls, header import,
  C/assembly/library files on the command line, static and shared
  libraries, targets from the C compiler, emulators for cross builds.
- **Standard library:** collections, text (`String`, `unicode`), parsing,
  `json`, `path`, `random`, `hash`, allocators (debug, arena, fixed,
  failing), `std.Error`, byte orders, `io` readers and writers, `fs`,
  `process`, `net` (TCP, UDP), `thread`, `atomic`, `time`, and
  `std.Stream` with blocking, thread-pool and event-loop implementations
  (`async`, `concur`, `await`, `cancel`, `select`, `Group`, `wait_for`).
- **Tools:** formatter, warnings (and `-Werror`), every error of a file
  at once, editor support, playground.
- **Documentation:** the book (18 chapters), the tour, the references, and
  two blog series, every code block tested.

## Decided against

Doc comments, multiline strings, immutable locals, block and loop values
(`break @blk value`, loop `else`), a `switch` expression, escaping closures, `comptime var`
in runtime code, variadic Nox procedures, operator overloading, `==` on
slices, implicit dereferencing or address-taking, wrapping or saturating
operators, operator methods on `bool`, building types from descriptions
(Zig's `@Type`) for now; a `format` method that `f"{x}"` calls on its own
(no hidden calls: `f"{x&.fmt()}"` asks for it, decided 2026-12-11);
packed unions (a bitcast between packed structs does the same, decided
2026-12-11).
