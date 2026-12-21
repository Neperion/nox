# Changelog

Nox follows semantic versioning with the 0.x rule: a minor version
(0.1 -> 0.2) may break code, a patch version (0.1.0 -> 0.1.1) never does.
Every breaking change is listed with how to update.

## Unreleased

- **Programs with the C library are linked without the system
  linker.** A native x86-64 Linux build of a program that uses the C
  library now links it with Nox's own linker as well, which writes the
  dynamically linked executable itself (imports, PLT, copy relocations,
  symbol versions, RELRO). It asks the C compiler how it would link
  (`cc -###`) and follows that: the same start-up files, libraries and
  options. Anything it doesn't understand links with the C compiler as
  before (`NOX_LINK_REPORT=1` says why; `NOX_LINK=cc` always does). The
  compiler links itself in about 50 ms instead of 200 ms, and its rebuild
  after an edit takes 0.55 s instead of 0.71 s; the 350,000-line
  benchmark with a call to `puts` rebuilds in 0.18 s instead of 0.32 s,
  in 211 MB instead of 256 MB.

- **An edit rebuild keeps more of the machine code it made.** The
  cache now keeps closures (lowering takes the variables a closure
  uses without writing their C), a literal written as a field's default
  (`skip: *[]T = []&`, by its bytes), and instances that name a type of
  `lib/builtin.nox` or of a C header first used while lowering
  (`u32.read`, atomics, `std.mem.zeroes` of a C struct); the types
  `Thread.spawn` and `Pool.spawn` hand their threads are declared at
  their module's top level, so the cache can name them. Before, each
  such procedure was lowered again after every edit, and the module it
  belongs to (`std/mem.nox`'s instances among them) couldn't be taken
  whole. The compiler's own edit rebuild takes 0.64 s instead of 0.82 s
  (lowering 32 ms instead of 180 ms; 164 units taken whole instead of
  143).

- **Programs with the C library are made of units too.** An x86-64
  Linux program in machine code that uses the C library is now linked
  from one object per module as well, so an edit rebuild takes each
  unchanged module's machine code whole, as it already did for programs
  without the C library. C functions and variables are reached through
  the GOT, since a shared library may define them (the linker makes
  that direct when the program does), and the C file beside the
  objects holds only what `main` and the program's C need, sorted, the
  same in every build, so the C compiler doesn't compile it again after
  an edit. The
  350,000-line benchmark with a call to `puts` rebuilds after an edit
  in 0.30 s instead of 0.33 s (its lowering 11 ms instead of 75 ms; most
  of what is left is the system linker, about 120 ms). Also fixed:
  `s.len -= 1` on a slice is lowered to machine code (it fell back to
  C), and a contested constant's name in a unit no longer depends on the
  C of its value.

- **`SpawnOptions.pass_fds` and byte seeds for `fuzz`** (#94, #95, found
  while building a Wayland compositor). A program started with
  `pass_fds` keeps those descriptors open at their numbers (Xwayland
  takes three at start), cleared of close-on-exec in the child only, so
  a program another thread starts meanwhile doesn't get them; on POSIX,
  `.unsupported` on Windows. `RunOptions` passes it on. `FuzzOptions.seeds`
  is a `*[]*[]u8`, so a seed can be bytes that aren't text (text seeds
  still convert).

- **Errors for plain mistakes say what the mistake is** (#86, #87, #88,
  found while building a Wayland compositor). A parameter name declared
  twice is an error (`duplicate parameter 'id'`; the second one used to
  win silently). `{p#s}` of a pointer to a byte array prints its text,
  as of the array or a slice of it, instead of its address. And six
  mistakes that said "not supported yet" now say what is wrong: an
  argument too many to a `with` block's method (`a.dupe(i32, items)`), a
  method the type doesn't have though other `with` blocks declare one of
  that name, a method of your own named `cat` or `repeat` (now just
  called), `u16.from(k)` of a union (a note points at `K.tag_of(k)`),
  `u32.from(p)` of a `*u8` (a note: `u32.from(p*)`), and `x mut&[a..b]`
  of a field that is already a slice. `Attr.size` where `Attr` has a
  variant `size` says the type's builtin `size` won, a `*` after an
  item of an array value notes that it is the item itself, and
  `with r := R{ .a = 1 } { ... }` says to put the literal in
  parentheses.

- **A first native build lowers on every core.** When a program's own
  modules have nothing in the cache yet (a first build, a cleared
  cache) and there are at least 256 KiB of them, the compiler lowers
  them in copies of itself first, one per core (up to 8, with `fork` on
  Linux and macOS), each its share of the modules and what they reach;
  the build then replays what they kept, as an edit rebuild does, so the
  program is the same as one built without them. The 350,000-line
  benchmark's first build takes 0.91 s instead of 1.17 s on 4 cores, and
  the compiler's own about 1.9 s instead of 2.0 s (much of its code is
  generics' instances and the library's, which copies lower twice when
  both reach them). `NOX_APART=0` turns it off, `NOX_APART=n` makes n
  copies whatever the size.

- **An edit rebuild takes each unchanged module's machine code whole.**
  A Linux program all in machine code (without the C library) is now
  linked from one object per module (its procedures, and its generic
  procedures' instances in another), plus one for the globals' data and
  the table of procedures. Each is laid out in the order its procedures
  are declared, so its bytes are the same whatever order the build
  lowered procedures in. The cache keeps each module's object, and the
  next build takes it as it is when none of the module's procedures
  changed and each name it uses names the same thing; for those
  procedures it asks again only what reaches other modules, not their
  code, strings or debug information. On the 350,000-line benchmark an
  edit rebuild takes about 0.15 s instead of 0.20 s, with 199 MB of
  memory instead of 229. The debug information has one compile unit per
  module, and procedures given the same name are numbered (`f_parse_2`)
  in the order of the modules declaring them instead of the order they
  were lowered in. A store of a constant into a global reached directly
  no longer writes 4 bytes off (it couldn't happen before).
- **`nox check` reads each file once before checking.** The first
  part of the lint, the search for C and the names each procedure body
  assigns are found in one walk of a file's syntax tree instead of
  three, before the checker starts. `nox check` of the 350,000-line
  benchmark takes 0.41 s instead of 0.43 s and the checker starts
  sooner in every build.
- **Reused procedures replayed with less work.** A procedure kept for
  later builds records each string it asks for, and the procedure
  checks jump to when they fail, once instead of at every check (most
  of its requests were the same few asked again), and the names the
  generated code gives are taken with one lookup when free. On the
  350,000-line benchmark an edit rebuild replays about 290,000 requests
  instead of 475,000 and takes about 0.19 s instead of 0.20 s, with 14
  MB less memory, and the cache's `lowered/` is 44 MB instead of 46.
- **A faster link for programs all in machine code.** The compiler's
  own linker lays out the whole executable first and then copies and
  relocates each piece of the program straight into its place in the
  file, on every core, instead of filling each section and copying the
  sections into the file again. The relocations of the code are
  converted once instead of twice, and the program's code grows without
  being copied. On the 350,000-line benchmark the link of an edit
  rebuild takes about 23 ms instead of 50, the rebuild about 0.20 s
  instead of 0.23 s, and memory goes from 323 to 242 MB (a build from an
  empty cache: 821 to 747 MB).
- **Faster native rebuilds after an edit, again.** Reusing a kept
  procedure looks up each different type and procedure it names once per
  build instead of once per mention, no longer works out its signature,
  finds debug types by address, and reads the cache's numbers, writes
  places and names procedures with less work. Telling generic
  procedures apart no longer evaluates parameter types that are
  pointers or builtin types. The 350,000-line benchmark rebuilds after
  an edit in about 0.21 s instead of 0.24 s.
- **No object file between the machine code and the linker.** A
  program all in machine code (x86-64 Linux, no C library) goes to
  the linker as it is laid out, without an object file written and read
  back, and the code is no longer copied into the object. The
  350,000-line benchmark rebuilds after an edit in 0.27 s instead of
  0.28 s with 333 MB instead of 394 MB, and builds from an empty cache
  in 1.075 s instead of 1.135 s with 825 MB instead of 898 MB.
- **Faster first native builds.** A build with nothing in the cache
  keeps each procedure for later builds with less work on the thread
  that lowers them: the intermediate form is written on the threads that
  make the machine code, and the build's state around each request is
  one weighed sum instead of 66 counts copied and compared. The
  350,000-line benchmark builds from an empty cache in 1.09 s instead
  of 1.26 s; the compiler, in 1.70 s instead of 1.83 s.
- **Faster native rebuilds again, and faster file reads.**
  `std.fs.read_file` reads a file straight into memory of its size in a
  few calls (it read 4 KB a call into memory that grew), and on Linux
  with the C library, `Stream.now` reads the clock without a system
  call. In the compiler, an edit rebuild no longer reads the clock for
  each procedure nor asks for the current folder for each declaration;
  the check record keeps what each module shows, a module's text is
  hashed once, the kept machine code is mapped rather than copied, and
  replayed procedures use flat tables. The 350,000-line benchmark's
  edit rebuild takes 0.31 s instead of 0.38 s; the compiler's, 0.83 s
  instead of 0.90 s.
- **Smaller f-string procedures.** The text between an f-string's
  run-time values is written with one call, joined with the `{x = }`
  labels and the values known while compiling (`f"{a} = {N}!\n"` writes
  `" = 7!\n"` at once, where it made three calls). With `--backend
  native`, f-strings written alike (same texts, value types and
  specifiers) share one procedure, as they already did in C.
- **Hover and go-to-definition know members named by `.name`.** The
  editor showed "field `op` (not resolved)" where only the type says
  which member a name is: `.end` returned or compared, `.{ .op = c }`,
  `Lexer{ .text = t }`, a prong `.number =>`, `x.err => e:`. The checker
  now notes them, so hover gives `variant .op: u8` and definition goes
  to the declaration (in `Result(E, T)`, to what `Result` returns).
  Methods the compiler provides (`u8.truncate(x)`, `T.has.decl("f")`,
  `(*str).is.hashable()`) go to lib/builtin.nox, and a modifier
  (`union.open`) is shown as one.
- **Typed operands keep their type when their value is known.** A local
  with a type whose value is known at compile time (nothing changes it)
  no longer adapts to the other operand of an operator: with
  `a: i8 = 64; b: u8 = 64;`, `a + b` was a `u8` (128) and `b + a` an
  `i8` (an overflow error), so the order and the values decided the
  type. Both are now "mismatched operand types 'i8' and 'u8'", as they
  are when the values aren't known. Untyped literals and constants still
  adapt, and an assignment still accepts a known value that fits
  (`c: u8 = a;`). **Breaking**: to update, convert one side,
  `u8.from(a) + b`, or use an untyped constant (`A := 64;` at the
  top level), which still adapts.
- **Native rebuilds parse only what they read of unchanged files.** A
  file whose text is the same as when the earlier build's check and lint
  found nothing in it, and every file of the library, are parsed
  lazily: their procedures' bodies are kept as their braces, the lines
  between them not even read (the earlier build noted where they are,
  in the cache's `checked/`), and a body is parsed the first time a pass
  reads it. The trees are the same as a whole parse's (every file of
  the library, the compiler, the tests and the examples, compared in
  `tests/compiler/parser.nox`). The procedure an f-string asks for is
  also made again from what it writes (its texts, and its values' types
  found by what they are), so a reused procedure with f-strings no
  longer needs its body checked again. The 350,000-line benchmark's edit
  rebuild takes 0.37 s instead of 0.44 s, 0.32 s of CPU instead of
  0.59 s, and 400 MB instead of 485 MB; the compiler's, 0.85 s instead
  of 0.89 s.
- **A type after every `name:`, and destructuring initializes.** A name
  declared by taking a value apart takes a type like any other
  declaration: `(a: i32, b:) = pair;`, `for (a: i32, b:) in pairs`, and a
  prong's capture `.x => v: i32 do` (all were "not supported yet"). The
  type must be the value's own, as for `x? => v: i32` and a `for`
  capture, and a literal takes it: `(e: u8, f: u8) = (1, 2);`. A type
  that differs is now an error that names both types everywhere, where
  `=>` said "not supported yet". `(a, b) = pair;` now initializes `a`
  and `b` declared without a value (`a: i32;`), where it reported "'a' is
  used before it is initialized", and `(e:, f:) = [5, 6];` takes an
  array literal apart.
- **Native builds check only the modules an edit changed.** A build that
  keeps what it lowers (`--backend native` with a cache) now also keeps,
  in the cache's `checked/`, what its check found of each of the
  program's own modules, and the next build doesn't check the bodies of
  a module whose text, and what the modules it sees show, are the same,
  if checking them said nothing then; nor lint a file whose text is the
  same. A body is checked when the build needs it after all (a
  procedure lowered again), and a check that finds an error or a warning
  checks the bodies it skipped too, so every message is the one a whole
  check gives. The program built is the same, byte for byte, as one
  built from nothing (the compiler after an edit for x86-64 Linux,
  Windows and AArch64, every test program built twice, and a series of
  edits with errors, warnings and new imports, compared). Comment-only
  lines no longer change what a module shows the others. The
  350,000-line benchmark's edit rebuild takes 0.42 s instead of 0.72 s
  and 490 MB instead of 755 MB; the compiler's, 0.88 s instead of
  1.13 s. Also, a type made by a type function is named without the
  last arguments that are their defaults (`Result(E)`, however it was
  written), and a `with` block's method's `Self` is always the type it
  is declared for.
- **Native builds reuse the instances of generic procedures too.** A
  procedure kept in the cache's `lowered/` files can now be an instance
  of a generic procedure or a `with` block's, found in a later build by
  what it is: the generic procedure and the arguments it was made for.
  Types are found the same way (a builtin by name, a struct or union by
  its module and name, or by the type function and arguments that made
  it, the others by their parts), so what a procedure names no longer
  has to sit in its own body to be found again, and it is kept in the
  generic procedure's module, its key holding what the modules of its
  arguments show. The object is still the same, byte for byte, as a
  build that makes everything (the compiler after edits, for x86-64
  Linux, Windows and AArch64, and every test program built twice,
  compared). An edit rebuild of the compiler reuses 8,370 of its 8,490
  procedures instead of 3,660; the 350,000-line benchmark's edit
  rebuild takes 0.74 s instead of 0.79 s.
- **Native builds reuse the machine code of unchanged procedures too.**
  A procedure kept in the cache's `lowered/` files now keeps its machine
  code beside its intermediate form, and a later build that reuses the
  procedure takes the code as it is (its symbols renumbered) instead of
  making it again, reading the intermediate form only when the code
  would come out different: where it reaches a symbol directly that it
  reached through the global offset table before, or the other way,
  which depends on what was defined when it was made. The object is
  still the same, byte for byte, as a build that makes everything (the
  compiler after edits, for x86-64 Linux, Windows and AArch64, and every
  test program built twice, compared). An edit rebuild of the
  350,000-line benchmark takes 0.70 s instead of 0.80 s, the compiler's
  own 1.10 s instead of 1.18 s. Thread-local globals on Windows and
  AArch64, which machine code reaches through the C file, no longer stop
  a procedure from being kept.
- **Native builds reuse the lowering of unchanged procedures.** With
  `--backend native` and the cache, each procedure declared at a
  module's top level (or attached to a type there) is kept, lowered,
  in the cache's `lowered/` files with what its lowering asked of the
  build, and the next build reads it back instead of lowering it again
  when nothing it may depend on changed, asking the build the same
  things in the same order: the object is the same, byte for byte, as
  a build that lowers everything (every test program built twice, and
  the compiler after edits, compared). What a procedure depends on is
  its module's text and what the modules it sees show of themselves:
  their text without the bodies of procedures that only calls read, so
  editing a body, even adding lines, re-lowers only its own module's
  procedures (the compiler after a body edit in `ir.nox` reuses 3,657
  of its 3,935 such procedures, where whole imported texts would have
  left 171). An edit rebuild of the 350,000-line benchmark takes
  0.81 s instead of 0.88 s; the compiler's own rebuild gains little yet,
  as most of its procedures are instances of generic ones, lowered in
  every build. `NOX_REUSE=0` turns it off and `NOX_REUSE_REPORT=1` says
  what was reused and why the rest wasn't.
- **The atomic-order lint checks procedures on every core.** The check
  that atomic stores and loads keep their order finds the calls it looks
  at in each procedure's body on the job pool, beside the rest of the
  check, and only the procedures that call an atomic operation are
  looked at closely on one thread, with the same warnings. An edit
  rebuild of the 350,000-line benchmark takes 0.86 s instead of 0.91 s.
- **Machine code takes less work, and edit rebuilds are 7% faster.**
  The assembler and the object writer add most bytes without a call,
  the register planner reads each instruction's operands without
  building a list and goes through the instructions for
  constants once instead of twice (again only when a value is used
  before the instruction that makes it), looking a key up in an empty
  hash map no longer hashes it, and on Linux a build no longer reads
  its program back to hash it (the hash is only needed where file times
  are in whole seconds). Lowered procedures go to the other cores every
  250 instead of every 1,000, which holds less memory and leaves less
  machine code to make at the end. An edit rebuild of the 350,000-line
  benchmark takes 0.90 s instead of 0.97 s and peaks at 700 MB instead
  of 760 MB.
- **Edit rebuilds do less for each check and each lookup.** In machine
  code, the places a check can fail at are written one after another
  into one constant instead of a string and a symbol each, and the
  compiler's hash maps and string hash do less for each lookup
  (`std.hash.bytes` reads a string's last bytes in a few overlapping
  pieces, with the same hashes). An edit rebuild of the 350,000-line
  benchmark takes 0.98 s instead of 1.03 s.
- **Faster object files and linking, and faster `T.read`/`T.write`.**
  The linker copies sections whole instead of byte by byte and finds
  each symbol's address once, the debug information looks files up by
  hash, and `u32.read(bytes, .little)` and `x.write(bytes, .big)` shift
  the bytes into place, which C compilers turn into one load or store
  (`List.reserve` and `resize` call into the allocator only when the
  list is full). An edit rebuild of the 350,000-line benchmark writes
  its object file in 55 ms instead of 65 and links in 39 ms instead of
  62, to the same program.
- **Checking is a sixth faster on several cores.** The lint's work inside
  procedure bodies runs beside the checker instead of before it, and the
  names each body assigns are worked out on every core before the
  checker needs them; compile-time floats are rounded with shifts.
  `nox check` of the 350,000-line benchmark takes 0.44 s instead of
  0.52 s, with the same warnings and errors.
- **Checking takes a third less memory.** A file's tokens are freed once
  it is parsed, and the syntax tree's lists no longer keep the room they
  outgrew. `nox check` of the 350,000-line benchmark peaks at 425 MB
  instead of 666 MB (of the compiler: 370 MB instead of 481 MB), and
  building it at 0.9 GB instead of 1.16 GB.
- **Less work for each check and each error in the compiler.** The
  compiler's error values are 24 bytes instead of 112 (the message is
  kept apart), so the millions of results it returns are smaller to clear
  and copy, and the native code generator writes a check's place and
  name by hand and remembers what it was last asked. Rebuilding the
  350,000-line benchmark after a one-line edit takes 8.5% fewer
  instructions; the errors and the machine code are the same.
- **Checking reads files on every core.** As soon as a file is parsed,
  the files it imports are read and parsed on the other cores, and the
  lint and the search for C of the program's own files run there too;
  the modules are still registered in the same order on one thread, so
  the errors and warnings are the same. `nox check` of the
  350,000-line benchmark takes 0.67 s instead of 1.2 s, of the compiler
  0.61 s instead of 0.8 s, and rebuilding the benchmark after a one-line
  edit 1.45 s instead of 2.1 s (the compiler: 1.5 s instead of 1.75 s).
- **Rebuilding after an edit is faster.** The register allocator finds
  where a value lives by walking back from its uses instead of solving
  every block for every value; field offsets, settled types and the
  answers of generic guards are worked out once; the lint's walk stops
  at the node's kind; the machine code of one batch of procedures is
  made on the other cores while the next is lowered; object files write
  numbers in one step; and `List.append` skips its growth check when
  there is room. Rebuilding the compiler after a one-line edit takes
  1.75 s instead of 2.05 s (35% fewer instructions), the 350,000-line
  program 1.95 s instead of 2.2 s, and the machine code is the same
  byte for byte.
- **Debug builds for macOS on Apple silicon make their own machine
  code.** The native code generator follows Apple's variant of the
  AArch64 calling convention (checked against clang: arguments past the
  registers take their own size, each `...` argument 8 bytes on the
  stack, an `i128` doesn't skip to an even register) and writes Mach-O
  objects with compact unwinding entries, which the system's linker
  links with the C part. It is the default for debug builds there
  (`--backend c` goes through C); no debug information for lldb in the
  machine code yet. A new test, `tests/lang/c_abi.nox`, checks every
  kind of argument and result against the C compiler, both ways, on
  each system.
- **Debug builds for AArch64 Linux make their own machine code.** The
  native code generator makes AArch64 code too, with its calling
  convention (AAPCS64, checked against gcc on every kind of argument and
  result: floats in vector registers, aggregates of up to four floats in
  as many, the others of up to 16 bytes in two integer registers) and
  the ELF relocations and unwinding rules of the machine. It is the
  default for debug builds there (`--backend c` goes through C); gcc
  still links. A debug build of the compiler for AArch64 takes 2.7 s
  instead of 12.6 s, and the compiler built this way writes, under
  QEMU, the same C for itself as the x86-64 one.
- **Debug builds for Windows make their own machine code.** The native
  code generator, until now x86-64 Linux's, makes x86-64 Windows code
  too: Windows' calling convention (as MinGW's gcc follows it, checked
  against gcc on every kind of argument and result), COFF objects with
  Windows' unwinding tables, so that exceptions, `longjmp`, stack traces
  and debuggers go through its frames, and debug information for gdb.
  It is the default for debug builds there, as on Linux (`--backend c`
  goes through C); MinGW's gcc still links. A debug build of the
  compiler for Windows takes 8.5 s instead of 32 s. On the way: code a
  constant condition never reaches (past a `return` under `if
  builtin.target.os == ...`) no longer makes machine code on Linux
  either, so it no longer fails to link when it calls another system's
  C function.
- **Debug builds through C compile faster.** Their C (which gcc compiles
  without optimizing) is shorter where the same thing comes back often:
  checked integer arithmetic calls one of the prelude's operations
  (`nox_add_int64_t`) instead of writing the check out, a `try` passing on
  its result's only error has no `switch`, and indexing a slice read from
  a variable keeps no copy of it. gcc spends a quarter less time on an
  arithmetic-heavy 70,000-line program (7.2 s instead of 9.6 s, its four
  cores together) and 5 to 15% less on others (the compiler 5%, noxed 9%,
  media's image and sound tests 12% and 15%); the programs run as fast as
  before. Optimized builds write the same C as before. `nox stack` lists
  such an operation where it is on the deepest path, as it lists
  `nox_check_index`.
- **Reading source files is faster.** The lexer skips the UTF-8 check
  and the column counting for lines that are plain ASCII, splits lines
  with a byte search, and finds a keyword's or symbol's text and an
  operator's binding power in tables made at compile time instead of
  searching for them. Checking hello world (which reads all of std)
  takes 39% fewer instructions (52 ms instead of 68 ms), checking the
  compiler 10% fewer.
- `nox build -o DIR/NAME` where `DIR` doesn't exist says so instead of
  failing with an error trace.
- **Checking is faster.** The instances of generic procedures and type
  functions are found by a hash of their arguments instead of a search,
  the lint reads only the program's own files (the library's are kept
  clean by its tests), a C header is read when one of its names is first
  used (std's are for systems and branches a program may not use: on
  Linux it uses none), and on Linux the compiler takes its memory in huge
  pages. Checking the compiler takes 30% fewer instructions (0.93 s
  instead of 1.26 s), checking hello world 74 ms instead of 138 ms;
  building hello world takes 79 ms instead of 169 ms, the compiler's
  debug build 2.3 s instead of 2.6 s. The output is the same.
- **The cache drops what it no longer uses.** An entry of the compiler's
  cache (C headers, objects, skipped builds and their programs) not used
  for five days is removed, as in Go's build cache: a build that writes
  to the cache looks for them once a day. Until now nothing was ever
  removed. `std.os.set_modified(path, ns)` sets when a file last changed
  (the cache marks what a build used with it).
- **`std.fs.rename` replaces a file already at the new name on Windows**,
  as it does elsewhere (C's `rename` failed there; now MoveFileEx). The
  compiler's cache relied on it: on Windows an entry written once was
  never updated (a build's C file placement, a skipped build's record).
- **Builds whose files haven't changed are skipped.** `nox build`,
  `nox run` and `nox test` note every file a build reads (sources,
  `builtin.read_file`, build.nox, C headers, C and assembly files and
  their headers) and the places an `import` looked first, and keep that
  in the cache with what the build made; the next build of the same
  command line in the same folder checks those first, and when none
  changed, `nox build` is done and `nox run` and `nox test` run the
  program kept in the cache, with the warnings shown again. Building the
  unchanged compiler takes 18 ms instead of 2.4 s, hello world 13 ms
  instead of 0.15 s. The C library and system libraries aren't looked at
  (as in Go): `NOX_CACHE=off` builds everything.
- **Native builds make their machine code on every core.** Once every
  procedure is lowered, the machine code of each is made on as many
  threads as there are cores (`NOX_NATIVE_THREADS=N` sets them), into
  the same object as before: on four cores the compiler's debug build
  takes 2.7 s instead of 3.1 s (its machine code 0.17 s instead of
  0.47 s), and a 350,000-line program's 2.7 s instead of 3.3 s.
  `NOX_TIME=1` prints how long each step of a build took and the memory
  in use after it.
- **Native builds use less memory.** A procedure's intermediate form and
  machine code are freed once its code is in the object, 1,000
  procedures at a time: the compiler's debug build needs 0.85 GB instead
  of 1.3 GB, the 350,000-line program's 1.1 GB instead of 1.85 GB.
- **Builds through C use every core, and an edit compiles only what it
  changed.** A program with more than about two megabytes of C (the
  compiler, most programs past 20,000 lines) is written as several C
  files of about a megabyte that the C compiler compiles side by side,
  one per core, and the cache keeps each file's object. A module stays in
  its file from build to build and the C names no longer depend on the
  rest of the program, so an edit compiles again only the files of the
  modules it touched. On four cores the compiler builds with `-O safe` in
  37 s instead of 150 s, in 10 s after a one-line edit, in 3 s with
  nothing changed; a 350,000-line program's debug build through C
  (Windows, macOS, Arm) takes 15 s instead of 51 s, and 4.4 s after a
  one-line edit. A procedure no other file names stays `static`, and
  optimized builds copy into a file the small procedures it calls (and a
  larger one it alone calls in a loop), so the program runs within about
  2.5% of one file's speed. `NOX_C_UNITS=N` sets the number of files (`1`:
  one).
- **`nox install`** installs the compiler that runs it, with its library,
  for the current user (`%LOCALAPPDATA%\Programs\Nox` on Windows, as the
  installer does, `~/.local/share/nox` elsewhere), puts it on the `PATH`
  and runs `nox setup`. From a checkout: `bin/nox install` after
  `bootstrap/build`, so projects use the installed nox while `bin/nox`
  stays the one being worked on. `--into DIR` copies the files only.
- **`build.nox` can name the Nox it needs**: `nox_version :=
  "0.1.0-dev.1";` is a minimum (Zig's `minimum_zig_version`, Cargo's
  `rust-version`). An older compiler stops with an error naming its path
  and version, in builds, `nox fetch` and the editor. Dev builds are
  numbered from now on (`0.1.0-dev.1`), in `compiler/version.nox`.
- **The editor and `nox check` show the same errors and warnings.**
  `nox check build.nox` reads it as a list of packages, as the language
  server does (no more "'deps' is neither exported nor used" and "not
  supported yet"), with syntax errors at their line; a `build.nox` that
  can't be read no longer stops `nox check` of the program before it
  starts. tests/ide/check.nox compares the two file by file. A compiler
  with no `lib/` beside it now says so when `import("std.nox")` fails.
- **`std.sort` sorts text and bytes** (issue #34). `sort`, `stable_sort`,
  `is_sorted` and `binary_search` take any type with `<` or an `order`
  method, so `std.sort.sort(names)` works on `*str` and `*[]u8` items.
- **Case-blind ordering and searching in `std.ascii`** (issue #35):
  `order_ignore_case(a, b)` (an `Order`, for `sort_by`),
  `starts_with_ignore_case`, `index_of_ignore_case`.
- **Reading the number at the start of a text** (issue #36):
  `f64.parse_prefix(text)` and `i32.parse_prefix(text, base)` give the
  value and how many bytes it took (C's `strtod`/`strtol`), and
  `Scanner.take_number(T)` reads one and moves past it.

- **An open union that names every value needs no `else`** (issue #25).
  `union.open(u2) { stay:, move:, cell:, split: }` holds nothing it
  doesn't name, so a `switch` with a prong for each is exhaustive.
  Unsigned tag types only, and every value must have its own name.
- **Bytes printed with no specifier warn** (issue #26). `f"{name}"` with a
  `*[]u8` or `[N]u8`, and `std.print(bytes)` (`println`, `eprint`,
  `eprintln`), print numbers: the warning asks for `{x#s}` (text) or
  `{x#d}` (numbers), which say the same as before without it.
- **`x* - y` is a dereference** (issue #28). With the `*` against `x` and
  a space after it, the `*` is a dereference whatever `x` is, so a value
  that isn't a pointer is an error instead of a silent `x * (-y)`.
  `x*-y` still lets `x`'s type decide, and `x * -y` multiplies.
- **A file imported only for its methods shows its own errors** (issue
  #27). `_x := import("x.nox")` is never read by name, so a syntax error
  (or a missing file) there used to show only as its methods missing
  where they are called. It is now reported at its line. A `\"` inside an
  f-string's `{...}` gets its own error: a string there takes plain
  quotes, `f"{e? orelse ""&#s}"`.
- `nox audit` ends with a line saying what its list covers: the build
  mode (with `-O fast` or `-O small`, that run-time checks are off in the
  whole program), whose files, and that it can't show mistakes no line
  marks (use after free, races). `nox audit -O fast` audits that build.
- The error for a local used where a value must be known while compiling
  (`buf: [n]u8`, `Vec(n)`) says where the procedure changes or points to
  it, the reason it isn't known.
- Docs: [bytes to text](docs/learn/bytes-to-text.md), moving code to the
  UTF-8 `str` by where the data comes from; the concurrency chapter says
  what a cancel does (where it's seen, partial operations, cleanup, each
  stream).

- **Fixed: `for` loops at the edges of their types** (from an outside
  review). `for x: u64 in 0..=u64.max` ran zero times (its 2^64 count
  wrapped to 0), and a `u128` range longer than 2^64 beside a short array
  stopped after one item; the loop index now runs to the last pass, so
  any count works. An open range no longer goes past its type: `for x: u3
  in 6.., y: in [1, 2, 3]` gave `x` = 8 (and 255 counting down), which an
  `?u3` then read as null. A checked build now panics when a pass needs a
  value past the type's last one, a build without checks ends the loop;
  a loop the other sequence ends first is unchanged. **Breaking** only for
  code that relied on an open counter wrapping (`for x: u8 in 0..` beside
  more than 256 items): count in a wider type, or wrap explicitly
  (`u8.truncate(i)`).
- **Fixed: a backwards range's bounds run in the order written.**
  `note(1)..note(4) by -1` called `note(4)` first.
- **Constants agree with the running program on `for` loops.** A loop
  computing a top-level constant took a snapshot of an array, while the
  program reads each item as its pass starts; both now read the item
  then (a write to a later item during the loop is seen). Loops with `by`
  and `T.saturating.shl` now run while compiling too. When a constant
  can't be computed, the error's note says where running it stopped.
- **Fixed: VS Code waited forever when it couldn't start `nox lsp`**
  (hover said "Loading..." for good and semantic highlighting never
  came): a compiler that can't be run (not on the PATH, a wrong
  `nox.path`) now answers every request with nothing, says so with a
  "Set nox.path" button, and the extension also finds the compiler where
  the installers put it. A server that crashed for good no longer
  leaves requests waiting either.
- **Fixed: the language server didn't follow packages.** Names reached
  through `import("media")` or `import("media/image.nox")` (a package of
  build.nox, in its folder or fetched) had no highlighting, hover,
  completion or definition; it now finds the package's file as the
  compiler does.
- **Fixed: what the language server reported differed from `nox check`.**
  A `build.nox` was checked as a program ("'deps' is neither exported nor
  used", "not supported yet"); it is now read as the list of packages it
  is, with its mistakes at their line. C headers of packages' native
  libraries (gpu's `webgpu/wgpu.h`) are read with the packages' include
  folders, as `nox check` does. `lib/builtin.nox`, opened by going to the
  definition of `import`, no longer shows errors (nor does `nox check`
  given its absolute path), and hover on `import` and the other builtin
  procedures shows their declaration.
- **Fixed: `std.math.byte_swap` on `u24`, `u40` and other types narrower
  than their storage** swapped the padding bytes too and cut the result
  (`0x123456` gave `0x341200`); it now swaps the type's `T.bits / 8`
  bytes.
- **Fixed: parsing types narrower than a byte.** `u3.parse("5")` panicked
  (the base 10 doesn't fit in a `u3`); it now gives 5, and `.overflow`
  for a number out of range. `T.parse` also takes a single `_` between
  digits only, as Nox code does: `"1__2"` is an invalid character.
  `json.parse` of such integers works the same way.
- **Fixed: `json.parse` of `f32` and other floats besides `f64`** read
  the number as an `f64` and rounded it again, which could give the
  wrong neighbour (`1.0000000596046448` as `f32` gave 1.0, not
  1.0000001); it now parses each type directly. A finite number too
  large for the type (`1e39` as `f32`) is `.overflow`, as for integers,
  not infinity.

- **Files can be mapped into memory** (issue #21). `file.map(s)` gives a
  `fs.Mapped` whose `bytes` are the whole file, read-only, paged in as
  they are touched (`mmap`; `MapViewOfFile` on Windows), until
  `unmap()`. `zip.open(view.bytes)` then reads an archive without loading
  it. The bytes are only as steady as the file (another program can
  change or shorten it), so `nox audit` lists each call as a `mapped
  file` (safety.md, U16). `.unsupported` on WASI.
- **UDP sockets can broadcast** (issue #19). `net.udp_bind(s, address,
  .{ .broadcast = true })` sets `SO_BROADCAST`, so `send_to` reaches
  255.255.255.255 or a subnet's broadcast address; without it the OS
  refuses with `access_denied`. `UdpOptions` is where later socket options
  go. A custom `Stream` vtable's `net_udp_bind` takes the options as a
  third argument.
- **Fixed: `x? mut& orelse null` into a `Result(E, ?*T)`** (issue #18)
  made C that didn't compile: the payload was wrapped instead of its
  address. The warning that `x?` panics no longer fires on `x? mut&`
  under `orelse` or `=>`, which handle the null.
- **A ZIP archive can stay in its file** (issue #21).
  `std.archive.zip.open_file(s, a, file)` reads the end record and the
  central directory alone; its `extract(s, a, entry)` reads a member's
  bytes from the file when asked. A program that keeps archives open no
  longer holds them whole in memory. `zip.Entry` has a new field,
  `header_at`.
- **`for` can take its items apart.** `for (n:, name:) in pairs { }`
  does `(n:, name:) = item` on each pass, with the rules of a
  destructuring declaration (tuples, structs, arrays; `_`; without `:`,
  existing variables), beside other sequences too. A slice's items are
  taken apart through their pointer; over `mut&` it is an error, since the
  parts are copies. It used to stop at "not supported yet".
- **A range in a `for` gives its start.** `for i: in ..n` no longer
  means `0..n`: it is an error that says to write `0..n`. Counting down,
  the start is the high bound: `0..n by -1` is n - 1 down to 0 (what
  `..n by -1` meant before), and `..n by -1` now counts down from n - 1
  without an end, like `0..` counts up, so it only goes beside a sequence
  that ends the loop. To update: write `0..` in front of every
  `for ... in ..n` and `..n by -k`. Slices (`x[..n]`) and switch prongs
  (`..0`) are unchanged.
- **`str` is its own type: bytes that are valid UTF-8** (issue #5). A
  `*str` is still a read-only `*[]u8` where one is expected, and `s[i]`,
  `s[a..b]` still give bytes; `s.part(a, b)` is the slice that stays
  text. Bytes become text only through a check: `str.from(bytes)` while
  compiling, `(*str).from(bytes)` (a panic in `debug` and `safe` builds),
  `(*str).parse(bytes)` (a `Result`); `(*str).from_unchecked` and
  `text.bytes_unchecked()` take it on trust, and `nox audit` lists them
  (safety.md, U15). A literal is typed as integer literals are: `str`
  unless it isn't UTF-8 (`"\xff"` is bytes, an error where text is
  wanted, naming the byte). A `*mut str` has no `s[i] = x` and no
  implicit `*mut []u8`.
  - What the OS names is bytes: paths, arguments (`main`'s `argv` is
    `*[]*[]u8`), environment variables, directory entries, the current
    directory. `std.path` works on bytes.
  - f-strings print text as text, and `*[]u8` and `[N]u8` as numbers;
    `{bytes#s}` prints bytes as text (U+FFFD for what isn't UTF-8).
  - `String` is `{ text: *mut str, capacity }`, built as `List` is:
    `s.as_str()` is now `s.text`, and there is no implicit `*String` to
    `*str`. `find`, `contains`, `starts_with`, `ends_with` and `eql`
    are gone from `String`: `s.text.index_of(...)` and the slice methods
    do it.
  - `Allocator.free` takes a read-only slice (`a.free(text)`), and
    `a.dupe_str(text)` copies text. `std.cli.parse` takes the program's
    `*[]*[]u8`, its fields `*str` (checked) or `*[]u8`, positional
    arguments as bytes; `std.json` parses bytes (its strings checked);
    `testing.expect_equal_strings` compares bytes; `term`'s `.paste` is
    a `*str` (U+FFFD for bad bytes); `js.Object.text` gives a `*mut str`.
  - Text methods (`trim`, `split`, `tokenize`, `join`, ...) give text;
    the byte methods (`index_of`, `eq`, ...) give bytes.
- `std.math`'s float functions (`sqrt`, `sin`, `cos`, `atan2`, `pow`,
  `floor`, `round`, `hypot`, ...) take an `f32` or an `f64` and give back
  the same type, so `f32` code no longer goes through `f32.from(...)`
  (issue #7). Breaking: an `f32` argument now gives an `f32` (write
  `f64.from(x)` to keep computing in `f64`), and an integer argument is an
  error (`sqrt(2)` becomes `sqrt(2.0)`, `sqrt(n)` becomes
  `sqrt(f64.from(n))`). A generic procedure has no single value, so
  `math.sqrt` passed as a `proc(x: f64) -> f64` needs a small wrapper.
- `std.math.round_even`: the nearest integer with halves to the even one
  (C's `rint`); `round` keeps rounding halves away from zero.
- Fixed: reading the environment on Windows (`std.os.env_vars`, a child
  process's environment) linked only with toolchains for the Universal C
  Runtime (MSYS2's ucrt64): std called `__p__environ`, which msvcrt lacks
  (Ubuntu's MinGW, MSYS2's mingw64). The C runtime's own header now picks
  the name (issue #9).
- A loop over a compile-time list (`T.fields`, `T.variants`, `T.decls`)
  takes ranges beside it for an index, `for v: in T.variants, i: in 0..`,
  each `i` a compile-time integer (was "not supported yet"; issue #12).
- Fixed: on Windows, a UDP socket's receive failed with `connection_reset`
  after a datagram it sent earlier bounced (nobody at that port); `udp_bind`
  turns that off (`SIO_UDP_CONNRESET`, `SIO_UDP_NETRESET`), so UDP works as
  on other systems (issue #14).
- A `with` block's procedure whose parameters don't name one of the
  block's parameters (`with U: type { count := proc() -> usize ... }`) is
  an error where it's declared: no call can decide `U`. The note shows the
  form that takes a type, `count := proc(U: type) ...` called as
  `count(T)` (issue #13). A call with more arguments than a generic
  procedure takes says so (was "not supported yet").
- A vector operator takes a value of exactly the item type as well as a
  literal: `origin + dir * fraction` with `fraction: f32` and
  `dir: Vec(3, f32)` (issue #8). Another type is still an error, whose
  note now says `f32.from(x)`.

- A warning for `x?` in a procedure that returns an optional: it panics on
  null, where Rust's and Swift's `?` would return it. `x? orelse return
  null` gives up; `x? orelse std.unreachable()` says null can't happen
  (that form now keeps the payload's own type, so `T.from(x? orelse
  std.unreachable())` works). Not in `test...` procedures, nor after `x`
  was compared with `null`.
- Fixed: `std.http.percent_decode` panicked on `%` followed by non-hex
  digits instead of returning null; `std.crypto.x509.time_from_der`
  panicked on a non-digit in a date.
- `List.remove_range(start, end)`, as `String` has.
- Errors that say what to write: `&v` (the address comes after: `v&`),
  `v&` where a pointer to write through is expected (`v mut&`, a C
  out-parameter), `s[a..b]&` on a slice (already a slice), `==` between a
  slice and an array (`s.eq(arr&[..])`), a slice method without std (was
  "not supported yet"), `x orelse { ... }` (one expression; test first),
  and an ambiguous `try` (the note writes the wrapping out).

- A `switch` on a value that exists only while compiling (a type, an
  `int`, a literal: `switch T { i32 do { } else { } }`) picks its prong
  while compiling and compiles only that one, as language.md said; a
  capture names the value.
- `static.thread` works inside a procedure, as language.md said.
- `"abc"&` converts to `*[3]u8` (also `?*[3]u8`) where the lengths match;
  a run-time slice to an array pointer is an error that says why.
- A static or typed top-level constant may take `orelse`
  (`static PORT: u16 = port_of(name)? orelse 8080;`), run while compiling.
- `if` with blocks used as a value (`x := if c { 1 } else { 2 };`) is an
  error that says `if` is a statement and points to `a if c else b`, and
  a loop used as a value says a loop is a statement; both said "not
  supported yet". So did a local declared with an unsized type
  (`s: []i32 = a[..];`), which now says to keep its address (`*[]i32`).
- `switch` used as a value, a labeled `if` and an `extern` declaration
  inside a procedure get final errors (a statement; label a block; at the
  top level) instead of "not supported yet".
- `==` and `!=` compare an inferred array (`c := [1, 2]`) with a typed one
  or another inferred one; comparing structs, arrays, tuples or unions of
  two different types is an error that names both.
- Code run while compiling does float arithmetic (`f16` to `f128`,
  rounded to the type as at run time): `X: f64 = square(1.5);` and
  `[usize.from(f(3.0))]u8` work; before, the `*` said "not supported yet".
- Nothing builds with the Python compiler (noxc) any more: it is
  archived, `sh bootstrap/build.sh --from python` is gone, and macOS
  builds from its committed seed (`bootstrap/seed/aarch64-macos.c`) like
  every other system. A system without a seed gets one from
  `bin/nox run bootstrap/seeds.nox -- ARCH-OS` on a machine where `nox`
  runs.
- `f128` builds through C on AArch64 and RISC-V 64 Linux and on
  WebAssembly: it is C's `long double` there (IEEE quad), written as
  `__float128` before, which only x86 has.
- `f80`, the x87's format, and `f128` exist on every target: where the
  C compiler has no such float (`f80` off x86; `f128` on macOS and
  Windows on Arm and on 32-bit Arm and RISC-V), the generated C keeps its
  bits and computes with std/start/compiler_rt_64.nox's procedures, as
  native code does. `f80` compiled to C's `long double` off x86 before,
  which isn't the x87's format there.
- The warning for calls that block the thread in code taking a `Stream`
  sees `Thread.join` and std.os.linux's waiting calls (`read`, `wait4`,
  `clock_nanosleep`...) in programs without the C library too; it saw only
  the C library's (`pthread_join`).
- tests/run.nox skips a file whose `// needs:` names another processor
  (`// needs: x86_64`) on the machine itself, as it did for WebAssembly.
- On Windows, a `std.stream.Evented` loop that waits with WSAPoll
  (`.{ .completions = false }`) sends without blocking the thread: a send
  bigger than the socket could take blocked it, and a reader in the same
  loop never ran.
- A C seed for AArch64 Linux, `bootstrap/seed/aarch64-linux.c`:
  `sh bootstrap/build.sh` builds Nox there with a C compiler alone, as on
  x86-64, without the Python compiler. `bin/nox run bootstrap/seeds.nox`
  writes it with the others. Tested in Ubuntu 24.04 for arm64 under QEMU,
  with no Python installed: the build, and the compiler built there writes
  the seed's C byte for byte.
- The C back end builds an f-string whose value is text read through a
  pointer (`{dir*}`, a `str`) followed by a call (`{e.describe()}`): it
  failed with "not supported yet" (tests/run.nox had one).
- The test suite is a Nox program: `bin/nox run tests/run.nox [-- pattern]`
  (it was `python tests/run.py`), with the same cases, tags and options
  (`--compiler`, `--timeout`, `--backend`), and `-j N` to choose how many
  cases run at once (all processors by default). A case whose tool is
  missing (QEMU, node, gdb, wasmtime...) is reported `SKIP` with the
  reason, no longer as passed. The tools of `tools/`
  are Nox programs too (`nox run tools/gen_grammar.nox`, `editors.nox`,
  `svd2nox.nox`, ...), and so are the language server's checks
  (`tests/ide/check.nox`) and the playground loop
  (`nox run playground/play.nox`). `bin/nox run bootstrap/seeds.nox`
  writes the seeds, `sh bootstrap/build.sh --from python` builds from the
  frozen Python compiler; `bootstrap/build.py` is gone. Python is needed
  only for the archived Python compiler and gdb's pretty printers
  (lib/gdb/nox-gdb.py: gdb's own extension language).
- `std.process.run` takes `env` (variables to set for the program) and
  `timeout` (nanoseconds: past them the program and the ones it started
  are stopped, and `timed_out` says so). `std.os` gains `try_wait`,
  `kill` (with its process group), `set_current_dir`, `env` and `group`
  in `SpawnOptions`, and `.file` in `StdIo` (a child's input or output
  from a file).
- `Stream.async` on `Evented` runs the task in place when the system has
  no room for another stack (Linux maps about 32,000 at once): past that
  it panicked with "access of inactive union variant 'ok'", and an
  `-O fast` build crashed or quietly stopped. `concur` fails with
  `.system_resources` there. A finished task's fiber keeps its stack for
  the next one (up to 1,024), so starting a task costs 0.1 to 0.3 µs in
  an `-O fast` build instead of 3 to 5 µs (three system calls and a page
  fault fewer).
- JavaScript glue: slices of structs and `js.Object`s reach JavaScript
  as arrays, a field that is a null optional is left out of its object,
  and unions cross as the variant's payload or, without one, its name
  (`.@"triangle-list"` is `"triangle-list"`), so WebGPU's descriptors
  can be Nox types.
- `std.jobs`: a pool of worker threads for short jobs, with groups to
  wait for (`spawn`, `wait`, which runs jobs meanwhile) and `each`, a
  loop cut into jobs. Without threads, jobs run where they are spawned.
- The error return trace of debug and safe builds is each thread's own
  (it was one for the program: threads returning errors at once mixed
  it up, a data race ThreadSanitizer found).
- `Key.{ .code = 1 }` is an error: a literal of a named type is
  `Key{ .code = 1 }` (`.{ ... }` alone takes the type from where it goes).
  To update: drop the `.` before the brace.
- Method calls through pointers find the type's own methods before the
  ones `with` blocks make, at every pointer level: `l mut&.hash()` with
  `Lexer.hash := ...` calls it, not std's `hash` for every type (which
  `*mut Lexer` also matched). To update: where a call meant the generic
  one, give the type's own method another name.
- Panics, failed checks and error return traces spell a place as compile
  errors do: the file as given (`src/main.nox:3:7`, it was `main.nox`),
  library files as `std/mem.nox` (they were the full path or the base name).
- A field whose default is `undefined` gives its struct no niche: an
  optional or `Result` around the struct keeps its own tag instead of
  reading one from bytes nothing wrote (with clang at -O3 a `Result`
  could take the error path). Such structs can grow by a tag. Nothing is
  written to such a field by a literal any more (it was a copy of an
  uninitialized temporary, kilobytes for a buffer; 0xAA in debug and
  safe builds, as before).
- Inline assembly: `builtin.assemble(text, inputs, Outputs, changes)` inside
  a procedure puts the text's instructions in its code. The inputs are a
  literal of registers (`.dx = port`) and of names the text writes as
  `%[name]`, in registers the compiler picks; the outputs a struct type,
  which the call gives; `changes` the other registers it changes, and
  `.memory = false` when it touches no memory. On every processor but
  WebAssembly, and in machine code on x86-64 (`--backend native`, also
  without a C compiler): the compiler's assembler now takes a kernel's
  instructions (`in`, `out`, `cli`, `rdmsr`, `lgdt`, control registers),
  SSE2's and 32-bit addresses too. `nox audit` lists each use. To update:
  `builtin.assemble` inside a procedure used to be an error.
- Linux system calls are library code: `std.os.linux.syscall(n, (a, b))`,
  inline assembly for each CPU (x86-64, x86, AArch64, Arm, RISC-V 64), in
  place of the intrinsic `builtin.syscall`. Its arguments are integers and
  pointers (a signed integer is widened with its sign, as C passes an `int`
  where the kernel reads a `long`); a wrong target or argument is an error
  at the call. `nox audit` lists the calls as before. To update:
  `builtin.syscall(n, args)` is `std.os.linux.syscall(n, args)`.
- `.inline`, `.noinline` and `.linksection` on an `extern` procedure are
  errors: its code is elsewhere (they were silently ignored).
- Packages: `import("gpu")` (a bare name) loads the package that the
  nearest `build.nox` names in its `deps` constant: a URL with its
  SHA-256 (no lock file), a folder (`.path`), or one download per target
  (`.targets`) for native libraries, with `.include`, `.lib` and `.link`
  for the C compiler and the linker. Builds fetch what is missing into the
  cache; `nox fetch` and `nox fetch --save NAME URL [--target T]`
  (tooling.md, Packages). `import("media/image.nox")` loads another
  file of the package `media`.
- `std.archive`: tar (ustar, pax, GNU long names), `.tar.gz` and zip
  (stored and deflated, ZIP64) readers, and `archive.unpack(s, a, bytes,
  dir, .{ .strip = 1 })`, which refuses paths that leave `dir`.
- `js.Object` holds its number as a plain `u32` (still never 0), so the
  frozen Python compiler can check std again.
- `builtin.stack_need(f&)` of a procedure named in the call is known at
  compile time: `static stack: align(8) [builtin.stack_need(run&) + 72]u8`
  gives a task exactly the stack it can use, with no allocator (a
  procedure that can recurse is a compile error there). The build
  measures the program, then makes it again with the answers. A pointer
  known only at run time still reads the table, as before.
- `nox stack` and `builtin.stack_need` measure frames with
  `-fno-stack-protector` where the build uses it (a program without the C
  library), as the build is made.
- `std.crypto`, all in Nox: SHA-1/384/512 and BLAKE3 (beside SHA-256),
  HMAC and HKDF over any of them, ChaCha20-Poly1305, AES-128/256-GCM
  (bitsliced, constant time), X25519, Ed25519, RSA (PKCS #1 v1.5, PSS) and
  ECDSA P-256/P-384 verification, DER and X.509 (chains, host names, name
  constraints), the system's trusted roots (`crypto.Bundle.system`), and
  `timing_safe.equal`.
- `std.tls`: TLS 1.3 over any reader/writer pair. `Connection.connect`
  (a client, checking the server's certificates against the system's
  roots) and `Connection.accept` (a server, with a certificate chain and an
  ECDSA or Ed25519 key loaded by `tls.Identity`). ECDSA signing and PEM
  private keys (`crypto.PrivateKey`) come with it.
- `std.http`: URLs, request/response heads, chunked bodies, and a client
  (`http.Client`, `fetch`) for http and https URLs, through
  `HTTPS_PROXY`/`HTTP_PROXY` when set, following redirects.
- `std.base64` (RFC 4648, standard and URL alphabets).
- `std.stream.Evented` sends without blocking its thread (io_uring SEND,
  IOCP `WSASend`; with `poll` and kqueue it waits for room, then sends
  without blocking): before, one client slow to read a large answer
  stopped every task of that loop.
- `Connection.shutdown(s, .write)` (also `.read`, `.both`; `os.shutdown`):
  closes one direction of a connection, as a server's lingering close
  needs. `VTable` has a new field, `net_shutdown`, with a default.
- `std.stream.Evented` with `poll` on Linux: loops on several threads can
  accept from one listener (it is made non-blocking; the loop that misses
  a connection waits again instead of blocking its thread in `accept`).
- `thread.cpu_count()` on Linux counts the CPUs the process may run on
  (`taskset`, cgroups' cpusets) with the C library too, as it already did
  without it; it gave every CPU online.
- `fs.Stat` (`os.Stat`) has `modified`: when the file's contents last
  changed, in nanoseconds since 1970 (whole seconds on Windows).
- `nox build --target wasm32-freestanding --js app.js`: JavaScript glue
  from the program's imports and exports, in JavaScript's own values;
  `std.js` (`Object`, `Bytes`), `proc.suspending` imports (they wait for
  a promise, through JSPI), and nox.js's `Objects` and `suspending(f)`.
- `std.math.vec`: vector helpers (`dot`, `cross`, `normalize`, ...),
  `Mat4(T)` (camera, projections, inverse) and `Quat(T)` on `Vec(N, T)`.
- `c.void(p)`: any pointer as C's `void *` (`[*mut]u8`, or `[*]u8` from a
  read-only one).
- A generic parameter's type may be computed from one bound before it:
  `proc(v: V, k: V.child)` matches `scale(v, 2.0)`.
- C backend: assigning an item of a vector in memory no longer takes its
  address (clang refused `&v[i]`).
- Fuzzing: `std.testing.fuzz(target, options)` in a test runs `target` on
  its seeds and the inputs kept in `testdata/fuzz/TEST/`; `nox test
  --fuzz[=TIME]` searches for an input that fails, guided by coverage
  (the C compiler's `-fsanitize-coverage`), and keeps it there.
  `builtin.is_fuzz()`.
- `nox test --coverage[=LCOV]` and `nox run --coverage[=LCOV]`: the lines
  of the program's files that never ran, and LCOV for editors.
- Benchmarks: `std.testing.bench(target)` in a test, timed by `nox test
  --bench[=TIME]`; `std.testing.keep(value)`.
- `std.unicode`: grapheme clusters (`graphemes`, `grapheme_end`, by UAX
  #29) and terminal columns (`width`, `grapheme_width`, `text_width`),
  from Unicode 18.0 tables written by tools/gen_unicode.nox.
- `std.term`: the terminal in raw mode, its size, and its input as events
  (keys with modifiers, the mouse, bracketed paste, focus, new sizes)
  through any Stream, so `stream.Evented` waits on keys next to sockets
  and timers; output buffered and sent at once. Linux and Windows. A
  panic gives the terminal back first (`std.panic_cleanup`).
- `std.time`: calendar dates (`Date`, `Weekday`), `DateTime` with RFC 3339
  `fmt`/`parse`, and time zones (`Zone`: the IANA database, `TZ` rules,
  Windows's setting; `offset_at`, `date_time`, `at`).
- `std.signal`: Ctrl+C and other signals as values read through a Stream
  (`Signals.open`, `next`, `close`), on Linux and Windows.
- `File.wait_readable(s, ns)` and `os.file_ready(handle, ms)`: waiting
  for input with a time limit. `VTable` has a new field,
  `file_wait_readable`, with a default. `os.Error` has a new variant,
  `not_a_terminal`, and `std.Error` a new one, `time`: a `switch` over
  either without `else` needs the new prong.
- `Stream.wait_while(word, expected, ns)` and `Stream.wake(word, count)`
  (Zig's `futexWait`/`futexWake`): waiting for a word that another task,
  a thread or the host changes. `VTable` has the two new fields, with
  defaults, so Streams made elsewhere keep building.
- wasm32-freestanding: a program waits by suspending (JSPI) when the page
  calls it through nox.js's `program.suspending` (or `runMain()`);
  `sleep` no longer holds the page there. A host with a loader of its own
  gives the module "nox" three more imports, `can_suspend`, `wait` and
  `wake` (lib/std/wasm.nox lists them).
- `std.WindowHandle`: a window's own handles (xcb, Xlib, Wayland, Win32, a
  Metal layer, a page's canvas), what a window library gives and a GPU
  library takes.
- Windows: a program that sleeps or reads a clock no longer needs MinGW's
  libwinpthread (it failed to link without `-l winpthread`, then needed
  its DLL): the blocking Stream uses Windows's own clocks, a
  high-resolution timer to sleep, and `WaitOnAddress` (Windows 8 or later).
- Programs for Arm and 32-bit RISC-V chips (`arm-freestanding`,
  `riscv32-freestanding`) keep only the code and data they reach
  (`-ffunction-sections`, `--gc-sections`): an empty Cortex-M program is
  0.4 KB. To update: a linker script of your own must KEEP the vector
  table (as vendors' scripts do) and any section only the script names; a
  `linksection` static is kept without it.
- Floats on those chips build with Clang alone: std has the float helpers
  the C compiler calls (Arm's `__aeabi_*` names, RISC-V's libgcc names),
  and on Arm the half-float conversions Clang calls, which libgcc lacks.
- A `c.str` constant passed to C as a plain pointer (a header's
  `const char *`) keeps its closing 0 byte.
- A file imported under two spellings of its path (a relative and an
  absolute one, or `../lib/x.nox` and the library folder's `x.nox`) is one
  module with one copy of its globals, so the C that `nox c` writes no
  longer depends on where the checkout is.
- Memory reached through a volatile many-pointer stays volatile when
  indexed or sliced: `p[i]*` reads and writes it as volatile, `p[a..b]`
  is a `*mut volatile []T`.
- A top-level constant array can be sliced at run-time positions
  (`FONT[at..at + 16]`).
- A procedure that only branches pruned for the target use (a Linux-only
  helper in a build for Windows) isn't checked for that target; one that
  nothing uses at all still is.
- `x86_64-freestanding` programs link static and not position-independent,
  as a kernel's linker script expects.
- A mistake in the assembly given to `builtin.assemble` is reported with
  where it was given and the assembler's message, and a failed link as a
  failed link, instead of as a compiler bug.
- Zero-sized types: `Allocator.create`, `destroy` and `mem.zeroes` take
  them (no memory is used), and the C backend writes them through pointers.
- A generic procedure takes `.{ ... }` for a parameter whose type isn't
  generic; `T.name(x)` calls T's own `name` before a generic method of that
  name; `p*&[..]` of a slice held through a pointer builds.
- `nox stack` names interrupt handlers written in assembly or C as not
  counted; the size line off chips says "code and constants, data".
- Clearer errors for: unknown members of builtin types (`str.from`),
  calling a type (`[?H(null)]`), `(a:, b:) := f()`, `==` on a union with a
  slice inside, `p&.take()` where `p` already is the pointer, a variant an
  enum parameter lacks, and a local holding an unsized slice.

## 0.1.0 (date to be set)

The first public release.
