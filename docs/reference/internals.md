# Compiler internals

The Nox compiler is written in Nox: `compiler/*.nox`, about 178,500
lines, built into `bin/nox` (`sh bootstrap/build.sh`, see
[Bootstrapping](#bootstrapping)). This page explains how it is organized
and how to extend it. The language itself is described in the
[language reference](language.md), the commands in the [tooling reference](tooling.md).

The first compiler, `noxc` in Python, is frozen and archived in its own
repository, [noxc](https://github.com/Neperion/noxc)
(its own page is `INTERNALS.md` there). `compiler/` was ported from it
module by module, and each file's header names the part of `noxc` it
follows, as a path in that repository; where the two differ, `compiler/`
is the language.

## Pipeline

```text
source ──lexer──▶ tokens ──parser──▶ syntax tree ──modules──▶ declarations
                                                                   │ decls, check
C ◀──cgen── typed form ◀──────────────────────────────────────────┘
│             │  ▲ ctrun runs it while compiling (constants, type functions)
│             └──lower──▶ IR ──x64──▶ machine code ──elf──▶ object
│                                                                │ nothing left in C:
└──cc──▶ executable  (driver; the linker joins the object to the C)  └──link──▶ executable
```

The checker comes first: it types each procedure body and writes it out as a
**typed form** (`typed.nox`) with every conversion, call target and value
known at compile time made explicit. The code generator only spells that
form in C, and the compile-time interpreter runs the same form. (`noxc` did
all three in one pass, generating C as it checked.) On the targets it makes
machine code for, the default there, the code generator first offers each
procedure to the native code generator, which makes machine code of it if it
can (see [The native code generator](#the-native-code-generator)).

Work is pulled, not pushed. The driver hands the code generator its
entry points (`main`, the `test...` procedures, `extern` exports); each
procedure is checked when the generator first writes it
(`Gen.write_proc` calls `Checker.check`), and the procedures it calls
join the queue (`Gen.drain`). So only code reachable from an entry is
checked and compiled. `nox check` is the exception: it checks every
procedure of the files it is given, called or not
(`diagnose.check_module`).

A build starts with that same check of its file, for the errors and
warnings, made with the build's mode and target (`nox.nox`). When it
finds no error, the build goes on from what the check made
(`driver.Checked`): the same program and checker, the bodies already
checked kept (`Checker.reuse`), the top-level statements already run
marked `done` (`modules.Run`), so nothing is loaded, checked or run
twice. `nox stack` and `nox size` build the program the same way, and
collect the names and places of its procedures meanwhile
(`cgen.StackInfo.names_only`). When something of it is C, `nox stack`
makes it again with notes of the pointers each procedure calls through
(`StackInfo.reports`), and so does the second build of a program that asks
`builtin.stack_need` and isn't all machine code. What `nox stack`, `nox
size` and `nox audit` print is kept like a build (`uptodate.nox`): asked
again when nothing changed, it is told again. A program
that asks `builtin.stack_need(f&)` at compile time is made several times
(`driver.compile_to_c`). One that is all machine code here is measured
in what a build of it made (`driver.native_rounds`, `measured_here`,
`lower.Native.stack_needs`) and made again with the answers, until they
are those it was made with. `stack_known.nox` keeps them in the cache,
and the next build starts with them (`modules.Program.stack_known`), so
one after an edit that leaves them as they were makes the program once.
What is kept of the build has their hash in its key, and nothing is kept
of one with a guess in it (`Decls.stack_guessed`). Other programs are
made once to learn which procedures they ask about (`Decls.stack_asked`,
each answer `check_call.STACK_GUESS`), then measured as `nox stack`
measures (`measure_stack_needs`: the C with its markers, the asked
procedures kept and taken as pointers so that the C compiler keeps them,
`Gen.take_asked`), then again with the answers (`Program.stack_known`,
by "path:line:col"), measured again until no answer grows, and made one
last time.

For a microcontroller's program built through C those rounds are the
build (`driver.in_rounds`): each compiles the program's C, in a debug
build several files (`splits_c`), with the flags of the build and
`-fstack-usage` and, beside it, runs the preprocessor whose output has
the calls, and the objects of the last round, whose answers held, are
the program's (`Built.objects`). What the C compiler made of a file is
kept in the cache with its frames and calls (`driver.Made`), and a round
takes the files it has in common with the first from that one. The
rounds after the first parse the files that the first parsed lazily
(`Program.parse_as`).

The second round is begun with the first, with the answers that the last
build's first round gave (kept in the cache by the procedures' names in C,
`write_answers`), so an edit that changes no answer waits for one C
compile, not for three in a row. When the first round then gives other
answers, that second round is thrown away and made again with those: the
program never depends on what was built before. What is wrong with a
program only with the older answers isn't told (`driver.guessing`). With
`NOX_REUSE_REPORT=1` the build says how many rounds it took, whether the
second was begun ahead, and how many C files were made.

A command runs in one arena (`std.heap.ArenaAllocator`), freed when the
process ends; the language server keeps one arena per version of each
open document.

## Files

| File | Contents |
|---|---|
| `nox.nox` | the command line: `build`, `run`, `test`, `c`, `check`, `fmt`, `lsp`, `audit`, `stack`, `step`, and the views that print what one stage made (`tokens`, `ast`, `typed`) |
| `memory.nox` | where the compiler's arenas take memory from: std's heap, asking Linux for huge pages (2 MiB) for blocks of 2 MiB or more, which halves the time the kernel spends mapping it; `Notes`, memory that each step of the optimizer takes and gives back, so that the next one writes over what the processor's caches hold already |
| `ahead.nox` | the memory of the main thread while it checks and builds, on Linux: one large part of the address space, whose pages another thread has the kernel make ready before they are needed |
| `grammar.nox` | generated from `grammar/*.json` by `tools/gen_grammar.nox` (don't edit): keywords, symbols, operators and their levels, builtin types and their members, the C backend's names, the known targets |
| **Front end** | |
| `lexer.nox` | source text to tokens, one line at a time (no token spans two lines); an f-string's `{ }` expressions are lexed in place |
| `ast.nox` | the syntax tree: a node is a position and a union of kinds, never changed once built |
| `parser.nox` | tokens to a syntax tree: a Pratt parser with binding powers from the grammar's levels, and three flags for the ambiguities (`no_struct`, `no_arrow`, `no_ternary`); the first error stops the parse. The tokens, and lists while they grow, are in memory of their own, given back once the file is parsed (`Parser.kept` copies a finished list where the tree stays). Lazily (`parse_noting`), the bodies of procedures outside a body are kept as their braces (`ProcLit.braces`) and parsed when a pass first reads them (`ProcLit.body`, any thread), and the lines between the braces that an earlier parse of the same text noted (`A.Region`) aren't even lexed |
| `lint.nox` | warnings decided on the syntax tree: unused imports and locals, top-level declarations neither exported nor used, a local declared again before its value is used, a type's own name instead of `Self`; `inside` and `under`, the nodes right under one, for every walk over the tree |
| `fmt.nox` | `nox fmt`: the standard layout (a group whose last item ends with its separator goes one item per line); the result must parse to the same tree |
| **Declarations** | |
| `modules.nox` | `Program`, `Module`, `Scope`, `Sym`: loading a file registers its top-level declarations without evaluating them and loads what it imports, depth first (a C header only once a name of it is looked up: `headers_named`); `X.name := ...` waits in `pending` until `X` can be evaluated; a `with` block's declarations become `Generic`s with their parameters and guards; where `lib/` is (`lib_dirs`) |
| `decls.nox` | `Decls`: name lookup (scopes, `using`, exports) and the evaluation of declarations on first use; type expressions; `require(...)` guards and why they fail; `Value`, the one union for everything known at compile time |
| `types.nox` | `Types`: interned types (a `Type` is a pointer, and equal pointers mean the same type; structs, unions and integers are nominal), layouts and niches |
| `target.nox` | the machine built for (C type sizes, `char`, `long double`, alignment), read from the C compiler's predefined macros or the table of known targets; choosing the C compiler for `--target`, once something needs one (`Compiler`) |
| `restart.nox` | the command run again in this process's place, when what the build went by turned out wrong (`again`): the library's files (`modules.nox`), or what the C compiler builds for (`target.nox`); without a record of the cache (`aside`), where an earlier build's notes had a mistake told that isn't this program's |
| `cheader.nox` | `import("x.h")`: a preprocessed C header translated into Nox source; `#pragma pack`, `packed` and `aligned` go to the type as `struct.ordered(pack, alignment)`, which only a header can write (types.nox `CLayout`) |
| `ccrun.nox` | runs the C compiler for untranslated messages (`LC_ALL=C`), where the compiler reads what it says, and several side by side (`Jobs`) |
| `c_files.nox` | the C and assembly files of the command line: their objects from the cache, or compiled while the program itself is (`begin`, `finish`); what makes one be made again (`nearby`: a header that would be found first) |
| `cache.nox` | the compiler's cache in the user's cache folder: preprocessed C headers, and the objects of the C that stays with `--backend native` (`driver.compiled_c`) and of the C files of the command line (`c_files.nox`), each with the files the C compiler read (`-MD`) and where it looked (`-v`), used only while those are unchanged; an entry is a file named by the hash of what made it, written whole, then renamed; using one sets its time (`used`). Once a day, or when builds have written an eighth of what the cache may hold (the size of the file `written` counts it), a thread beside the build (`trim`, `sweep`) removes those unused for five days and, if the rest is too much, those used longest ago; it ends 0.2 s after the build at the latest (`swept`), and the next build goes on |
| `packs.nox` | the entries of the cache's `lowered/`, `optimized/` and `texts/`, hundreds for a build from nothing, in a few files: what a process keeps there goes into one new file, a pack, each entry after its name (`to_write`, `Job.write`), and an index says where each is (below) |
| `inputs.nox` | what a build reads, noted once `start` is called: each file with the hash of the bytes used and the time it changed last (`settled`), the files an `import` or the search for a build.nox looked for, the header entries of the cache it took, the libraries of its packages by size and time, and the warnings it wrote |
| `uptodate.nox` | skipping a build that would make what it made before, or a `nox check` that would say what it said: `find` names the build (command line, folder, compiler, target, variables) and looks at what its entry in `builds/` says it depended on; `keep` writes the entry once the build succeeds, with the program of `nox run` and `nox test` beside it |
| `project.nox` | the `programs` and `steps` of a `build.nox` (tooling.md, "Programs", "Steps"), parsed and never run: `asked` puts a program's options in the place of its name on the command line, `build_all` builds each in a compiler of its own, `who_makes` is the note for a file that isn't there and that a step makes |
| `steps.nox` | the steps a build needs, run before it: which files something makes (`Maker`: a step, or a program with an `.out`), first of what the last build read (`bring_files`), then of what the program's files name (`reached`), then of what only the check found it to read (`found_late`, after which the command is run `again`). A step's program runs in a compiler started with `--for-step=` and `--noted`; `std.os` notes what it opens in the file `NOX_STEP_NOTES` names (`note`, only where `builtin.is_step()`), and `noted` makes the step's record of it, kept in the cache's `steps/`; `nox step` |
| **Checking** | |
| `typed.nox` | the typed form: `Expr` (type, kind, known value, whether it is a place), `Stmt`, `Body`, `Local`, `Global` |
| `check.nox` | `Checker`: signatures, procedure bodies, globals and constants, blocks and scopes, placeholders for untyped locals, compile-time runs, recovery for `nox check`, notes for editors |
| `check_expr.nox` | expressions: names, operators and folding, members, indexing, slices, addresses, literals, `orelse`, f-strings |
| `check_call.nox` | calls of procedures, methods, builtins (`Checker.intrinsic`), C functions and generic procedures, and their instances |
| `check_convert.nox` | implicit conversions, each written out as a `convert` node, and their errors |
| `guesses.nox` | the notes for a name that isn't there: what other languages call a thing and how the library does it (`list.push`, `std.time.now`, `@intCast`; the tables), and the nearest name of the module or type (`Near`: capitals and `_` left out, a letter or two apart). Asked only once an error is certain: nothing here changes what a program means |
| `library_guesses.nox` | the same for a package: the list in the `guesses.nox` beside its build.nox (docs/reference/libraries.md), read by the first error that asks |
| `habits.nox` | the notes for the syntax of other languages (`let x = 1;`, `x++`, `fn f() { }`) |
| `same_name.nox` | the notes for two types that a message writes the same way (`'*Image' to '*Image'`): the files that declare them, and the package that is in the program twice (`Program.taken_twice`) |
| `check_stmt.nox` | statements: declarations, assignments, `if`, `switch`, loops, conditions and `=>`, definite initialization |
| `after_call.nox` | what a procedure's body tells its callers about memory, read from the syntax: what it frees, what the pointer it returns is into, which fields it changes, whether it reads what a `*mut` parameter points to before it writes it; part of the declaration's key (`pieces.nox`), so an edit of it checks the callers again |
| `after_undefined.nox` | uses of what was made undefined (`list mut&.drop(a);`), followed through a checked body in the order it runs: fields, what pointers lead to, `defer`s, loops; and of pointers to the value of an optional or a union set to null or another variant since |
| `used_at.nox` | the notes that say which instance of a generic procedure an error is in and where the program uses it (`in largest(T = *str), used at sort.nox:20:23`), from the uses each instance keeps (`Checker.used_here`), and those the last check's record has |
| `check_flow.nox` | lifetimes: addresses of locals that must not outlive them (stored, returned, kept by a thread), seen through one call; pointers into containers that a call may move |
| `cformat.nox` | printf and scanf calls checked against their format string |
| `fstring.nox` | f-string format specifiers, and formatting values known at compile time |
| **Compile time** | |
| `ctrun.nox` | `Machine`: runs typed bodies while compiling (`SQUARE := square(7);`, `List(i32)`, top-level statements); every item is a cell pointers can point at, as in Zig. A constant's value is made once (`Checker.constants`), by a `Machine` of its own, so that neither the value nor the limit on steps hangs on who reads it first; one that code could change through a pointer it holds is made for each read |
| `ctfloat.nox` | exact floats (`m * 2^e`), rounded to each type's precision as the hardware rounds; untyped float constants have `f128`'s precision |
| **Back end** | |
| `cgen.nox` | `Gen`: the parts of the C file, C names, C types in dependency order with a `_Static_assert` of each layout; `StackInfo` for `nox stack` |
| `cgen_prog.nox` | constants and their C spelling, procedures (`write_proc`, the queue), globals (C static initializers only: no code runs before `main`), `extern`s, the whole program and its `main` |
| `cgen_expr.nox` | expressions: checked arithmetic, conversions, calls, builtins (`Gen.intrinsic`), f-strings, `try` and `orelse`; what needs statements is a GNU statement expression `({ ... })` |
| `cgen_stmt.nox` | statements: blocks, loops and `switch` as C blocks; `break` and `continue` run the `defer`s they leave, then jump; those a `return` leaves are at the procedure's end (`write_exits`) |
| `entries.nox` | tables of procedures (interfaces) whose entries nothing reads: which fields are entries, what reads one, and the procedures held back until something does (`Gen.hold`, `Gen.entry_read`), for both back ends |
| `levels.nox` | procedures that take a proof from `std.cpu`: the level of a type `On(...)`, what they call compiled again for it (`Gen.at_level`), and wide vectors handed over in memory, whatever each side is compiled for (`Gen.carrier`) |
| `cgen_units.nox` | the C as several files that compile side by side (`Gen.units`): what goes in which, what each declares, the small file of edited procedures, the tables of places |
| `crew.nox` | many jobs alike shared out between the cores (`side_by_side`), for `cgen_units.nox` |
| `deep.nox` | whether the stack has room for one level more of what a program nests (`has_room`): asked by what calls itself for each level, the parser, the checker, the formatter, the editor's names and the C readers |
| `prelude.c` | the C runtime pasted at the top of every program (`builtin.read_file("prelude.c")` in `cgen_prog.nox`): slices, panics, checks, error return traces, the crash handler |
| `wgsl.nox` | GPU kernels and shaders: a `proc.kernel`, `proc.vertex` or `proc.fragment` and the procedures it calls, from their typed bodies, as one WGSL module (`compile`, the value of `builtin.gpu.kernel` and `builtin.gpu.shader`), with the CPU's checks as calls that set a fault record (`wgsl_fault.wgsl`); what the GPU can't do is an error at its node. A pointer into a buffer is the place's own text (`Place`), a procedure written once for each such place. Textures are `lib/builtin/gpu.nox`: opaque types whose methods call WGSL's functions through `builtin.gpu.wgsl(name, R, (args...))` (`W.wgsl_call`); what the kernel does with each is found while writing it (`Facts.uses`). WGSL of the program's own (`gpu.wgsl(text, inputs, Outputs)`, and a text at the top level with `extern`s) is read word by word by `wgsl_text.nox`: `W.text_call` and `W.extern_call` put it into the module, with places for its pointers and only what is used of a file. A shader's values become WGSL locations, one for each number or vector (`W.parts`, `W.shader_entry`) |
| `wgsl_text.nox` | WGSL of the program's own (`builtin.gpu.wgsl`): its words with `%[name]`, what is wrong with a text that needs no more than the text to tell, and what a file of functions declares (names, parameters, types), for `check_call.nox` and `wgsl.nox` |
| **Native back end** | |
| `ir.nox` | the native code generator's intermediate form: a procedure is blocks of instructions on numbered values of a machine type (`i8` to `i128`, `f16` to `f128`, `ptr`), stack slots for locals and anything bigger, calls with the scalar parts of each aggregate (for the calling convention) |
| `lower.nox` | the typed form of a procedure to the intermediate form (`try_proc`), or the reason it can't yet; `Native`, the object being built |
| `identity.nox` | what a type, compile-time value or procedure is, written so that a later build finds the same one (`describe_type`, `find_type`, `describe_proc`, `find_proc`): a builtin by name, a struct or union by its module and name or by the type function that made it and its arguments (`Decls.made_of`), or by the procedure whose body declares it (`Checker.local_type_home`), a closure by its procedure and where in it it is, both with that body's text (`Names.body_text`: no other module's key says when it changes), an instance by its generic procedure and arguments, a `with` block's by what it is attached to, as that is written, and which of its name in the module it is (`Names.owner_text`, `Names.generics_named`); each description is read back once to check it finds what it describes |
| `reuse.nox` | a procedure's intermediate form and machine code kept in the cache with what its lowering asked of the build (`record`, `finish`, `keep_code`), and read back in a later build that asks it all again (`replay`) instead of lowering it, its code used if this build would make the same (`settle`); each module's key (`Store.new`: its text, what all it names says, `reach.nox`, and what the library's modules it sees show, `interfaces`); the units such a program is made of, kept whole (`Store.keep_unit`), and the parts of `whole.nox`'s graph: what a procedure is (`who_of`, `who_is`) and what it asked of the build (`scan_step`, `ask`) |
| `pieces.nox` | a module's text by its declarations: which of them the others see (`look`), and a key of each made of its own text and that of those it names (`Look.pieces`), by which a build finds what an edit of the file left as it was |
| `reach.nox` | what each declaration of the program's own modules says and names, in whichever file (`Reader`, by the text alone; kept in the check record by module), followed from one to the next (`follow`, `Graph.solve`): the keys of the declarations and of the modules by which a later build finds what an edit can't have changed |
| `made.nox` | the instances of generic procedures a check made, kept in its record: after an edit of such a procedure's body the next check makes and checks those again, not what calls it (`changed`); and where each is used (`Users`), for what is told of one |
| `looks.nox` | what a declaration or a procedure asked of how types are laid out, kept with what was made of it, and the answers of this build (`Answers`); in a check, for which declarations each question was asked (`by_declaration`) |
| `surroundings.nox` | what the machine code kept in `lowered/` was made with besides the program's own modules (the library's files, C headers, what was looked for): a list that builds only add to, kept machine code under its number (`agree`) |
| `forms.nox` | the intermediate form of a procedure as bytes, for the cache's `lowered/` and `optimized/` (`write`, `read`): it names symbols and the places of failed checks by the order it first names them (`Refs`), so the same form is the same bytes in every build, and has the same hash (`Kept`) |
| `whole.nox` | the graph kept with each unit of machine code (`written`, `open`): its procedures, which others each names and what else each asks of the build, so that a later build walks numbers instead of replaying procedures (`lower.Native.visit`), and takes the unit as it is |
| `unchanged.nox` | what a check (`nox check`'s, a native build's, the language server's) found of each of the program's own modules, kept in the cache's `checked/` (`Plan.make`, `Plan.save`): its key, whether its bodies' check and its lint said anything, whether it uses C, the imports met, the files read, where the bodies of its procedures and of the library's are; the next check of that program parses a file of the same text lazily (`Plan.lazily`), doesn't lint one that found nothing (`Plan.lint_known`), nor check the bodies of a module whose key is the same (`Plan.decide`), its declarations (`Plan.settled`), or the bodies of an edited one that the edit left as they were (`Plan.hold`) |
| `crashed.nox` | what happens when the compiler itself panics or crashes: it says that this is its own mistake, and has the program's next build start from nothing (`watch`, `on_panic`, `word`) |
| `outline.nox` | where the bodies of a library file's procedures are, told by its lines before it is lexed, for a build that no record tells (`bodies`) |
| `lint_kept.nox` | what the lint found of a file, by its declarations, so that after an edit it reads only what the edit changed: what its top level names, and of each procedure that nothing was said of its text's hash, the names it reads and where its body is (`write`, `find`) |
| `kept_data.nox` | the data of a program's globals, kept in the cache's `checked/` for the next build of the same program (`open`, `Data.save`), which takes that of a global whose value can't have changed instead of working it out (`lower.Native.kept_global`) |
| `units_ahead.nox` | what the last check or build of a program used, read on other threads while the next one loads and checks it: the program's unchanged files that something looked into and, for a build, the units of machine code it kept and the C headers its lowering asked for |
| `lean.nox` | what a procedure that isn't optimized does twice, left out before its registers are given (`lean`): copies to temporaries only passed or returned, zeros written over at once |
| `regalloc.nox` | where each value of a procedure lives (`plan`): constants and the addresses of slots and symbols are made where they are used, the others get a register by linear scan over their live ranges, or a place in the frame, and which temporaries share one there (`share`); not for optimized code, which `opt_regs.nox` does |
| `x64.nox` | the intermediate form to x86-64 machine code, with the System V calling convention or Windows' |
| `x64_asm.nox` | an x86-64 assembler: the instructions `x64.nox` uses, labels, relocations, the rows of the line table |
| `a64.nox` | the intermediate form to AArch64 machine code, with the AAPCS64 calling convention (Linux) and Apple's variant of it (macOS) |
| `a64_asm.nox` | an AArch64 assembler: the instructions `a64.nox` uses, in the same buffer, labels and relocations as `x64_asm.nox`'s |
| `a64_text.nox` | the assembler of inline assembly in AArch64 machine code: GNU as's syntax to its words |
| `opt.nox` | the optimizer of optimized builds, on the intermediate form (see "Optimized builds"): which passes run, in what order; each of the files named `opt_*` is one, or what they share |
| `opt_graph.nox` | a procedure's blocks as a graph: what comes before each, dominators, loops (`Graph.arrange`, in memory used again: a large procedure is arranged a hundred times), how often each runs (`Graph.guess`) |
| `opt_slots.nox`, `opt_vars.nox` | locals and temporaries split into parts, and the parts that nothing takes the address of made values, with phis where paths meet |
| `opt_values.nox` | constants folded, repeated work and checks that can't fail removed, loads of what was just stored, divisions by constants |
| `opt_early.nox`, `opt_same.nox` | loads that a loop repeats made once before it; which procedures only give a value, and calls of them that ask the same as one before |
| `opt_limits.nox` | the limits that every turn of a loop leaves its variables within |
| `opt_bytes.nox` | copies, fills and comparisons of a few bytes, a number known here, as loads and stores instead of a call |
| `opt_checks.nox`, `opt_copy.nox` | the checks of a loop done once before it, and a copy of the loop without them; the blocks of a loop copied, for that and for `opt_unroll.nox` |
| `opt_blocks.nox`, `opt_loops.nox`, `opt_vector.nox`, `opt_unroll.nox`, `opt_turns.nox`, `opt_steps.nox`, `opt_memory.nox`, `opt_wide.nox`, `opt_halves.nox`, `opt_win.nox`, `opt_wasm.nox` | blocks joined and branches of known outcome skipped; work moved out of loops; loops over arrays with vectors; loops of a few turns as those turns; last calls to itself as turns; addresses in loops that go up by a constant; loads and stores side by side as one; 128-bit integers as two of 64; two values of 16 bytes as one of 32 for AVX2; what Windows passes by the address of a copy as that address; what WebAssembly has of its own |
| `opt_unswitch.nox` | what a loop asks each turn though the answer stays the same, or changes only once: asked before it, with a loop for either answer |
| `opt_outer.nox` | loops that have loops in them, several turns at once on vectors |
| `opt_lanes.nox`, `opt_parts.nox` | numbers side by side that are each made as the next one, on vectors; loads of several numbers at once that are only taken apart as a load for each, and numbers that are only asked for as a float (or an integer) as one |
| `opt_after.nox` | what the ways of an `if` store in one place, stored once after them |
| `opt_weave.nox` | vectors put together from the numbers of others (`shuffle`, a block turned around, bytes of a picture in another order), and stores side by side of such numbers: the fewest instructions that move them all at once |
| `opt_terms.nox` | products of vectors of 32-bit integers that fit in 16 bits, and sums of them, two products in one instruction; the other products as what the processor has (x86-64) |
| `opt_masks.nox` | whether anything in a vector's mask holds, or all of it, asked of the vectors at once (x86-64) |
| `opt_choose.nox` | branches that only choose a value as that choice, without a jump; two branches that ask whether a number is in a range as one |
| `opt_chains.nox` | many tests of one number, one after another, as a jump table |
| `opt_unread.nox`, `opt_tails.nox` | writes to locals that nothing reads left out, copies cut down to what is read of them, a local copied into another as that one; with `-O small`, blocks that end alike made to share their end |
| `opt_inline.nox`, `opt_program.nox` | calls replaced by the body of what they call; the program's procedures in order, callees first, on every core |
| `opt_keep.nox` | what the optimizer made of each procedure, and its machine code, kept by unit in the cache's `optimized/` and found there by what they were made of (`Keep.find`); what a caller can tell of an optimized procedure, as a number (`Keep.tell`); what one procedure became taken for others of the same build that are the same but for names (`Keep.share`) |
| `opt_units.nox` | whether a unit an earlier build kept is right in this optimized program, whose other procedures decide what became of its own (`round`) |
| `coverage.nox` | the report of `--coverage`: what the program counted, and the procedures nothing calls |
| `fuzzed.nox` | `nox test --fuzz` in machine code: a procedure made to tell which ways its code goes and what it compares |
| `places.nox` | the places in the source that machine code names (`FILE.nox:LINE:COL`), told by the declaration they are in, and written again in a unit an earlier build kept when they are on other lines |
| `opt_x64.nox`, `opt_regs.nox`, `x64_opt.nox` | optimized x86-64 code: the last shape (addresses with an index, operands read from memory, numbers changed in memory), the registers, the instructions |
| `opt_late.nox` | where the frame of a procedure is made, if only some of its ways need one |
| `opt_proof.nox` | whether `opt_regs.nox` did right (`NOX_PROVE=1`): what each register and each place in the frame holds, followed through the code, and that whatever is read is there |
| `opt_hold.nox` | constants that no instruction of a processor holds, kept in a register while a loop goes round |
| `opt_a64.nox`, `a64_opt.nox` | the same for AArch64, with the same `opt_regs.nox`: the last shape (addresses with a shifted index, operands shifted or extended, products added), the instructions |
| `share.nox` | with `-O small`, machine code of either processor that ends alike made to share its end |
| `opt_t32.nox` | the last shape for 32-bit Arm: addresses with an index, shifted and small operands, branches and choices, products added |
| `opt_words.nox` | procedures for a processor of 32-bit words: numbers of 64 bits as two of 32, floats without an FPU as the integers of their bits, calls word by word as Arm's procedure call standard makes them, the C compiler's helpers for what the processor can't do; debug builds go through it too |
| `opt_divide.nox` | whether something is a multiple of a constant (`n % 15 == 0`), asked without dividing |
| `opt_shape.nox` | what the last shapes of all share: a branch on `x or y` as two, a comparison right before the branch that asks about it, a division and its remainder as one |
| `dwarf.nox` | the debug information of the machine code (DWARF 5): the unit, each procedure with its parameters and locals, their types (the C backend's, defined as the C defines them), the line table, the address ranges |
| `thumb.nox` | the machine code of Cortex-M procedures, debug and optimized, their values in the registers `opt_regs.nox` gives them |
| `t32_asm.nox` | the encoder of its Thumb instructions, each in 16 bits where those will do, with branches, tables and numbers behind the code as short as their distance allows |
| `t16_asm.nox` | the same instructions as a Cortex-M0 has them: of 16 bits, on r0 to r7, two operands, so that some take several of them and a register to work in |
| `t16_seen.nox` | what the registers and the frame hold while that code is written, so that nothing is put where it is already |
| `t32_above.nox` | which registers hold something above the bits of a small integer, and who would mind: where to clear it |
| `t32_text.nox` | an assembler of the text of inline assembly in such procedures (ARMv7-M's instructions, or ARMv6-M's, without the FPU's); what it doesn't know leaves the procedure to the C compiler |
| `elf32.nox` | the ELF relocatable object of such a program, for the linker of its linker script |
| `elf.nox` | the ELF relocatable object: `.text`, the data (`.rodata`, `.data`, `.bss`...), symbols, relocations; as a file (`write`; a unit's object, `file_of`) or as the linker here reads one (`object`) |
| `copies.nox` | copies of the compiler (C's `fork`; Linux and macOS) for work that fills the same tables as it goes, which threads can't share: making and ending them, the pipes between them, and the numbers of the modules to do, which each takes from as it goes (`Work`); how many there are after an edit (`after_edit`) and when they leave a core to the compiler's own process (`give_way`) |
| `windows.nox`, `twins_windows.nox`, `posix.nox` | what the compiler itself declares of Windows and of the C library (`extern`); only a compiler for such a system loads them, with `nowhere.nox` in their place on others, so that the one for Linux is a program without the C library |
| `checks_apart.nox` | the bodies of the program's own modules checked in such copies (`start`, `next`), when many need it, and what each found, told to the build as a record of an earlier check is (`tell`, `take`) |
| `apart.nox` | a first native build's own modules lowered in such copies (`lower_apart`), in those that checked them if any did (`lower_mine`), each what no other has taken, for the build to replay; and what it made written to the cache in another copy while it links (`keep`) |
| `parts.nox` | what those copies lower handed over module by module (`Teller`), and the build's process taking it as it comes: which procedures wait for a copy (`Coming`) |
| `units.nox` | a program all in machine code as one object per unit (a module's procedures, its instances', the f-strings', the helpers'), each laid out the same whatever order its procedures were lowered in, and one more for the globals' data and the table of procedures (`objects`) |
| `macho.nox` | the Mach-O relocatable object (macOS on AArch64): `__text`, the data, compact unwinding entries, symbols, relocations |
| `asm.nox` | an x86-64 assembler of GNU as's AT&T syntax, for the global assembly (`builtin.assemble`, std's start-up code) of a build that needs no C compiler and for inline assembly in machine code (`x64.nox` `Gen.assembly`): the general instructions, a kernel's, most of SSE's up to SSE4.2, AES's, SHA's, `pclmulqdq` and those of `asm_vex.nox`, the bytes GNU as makes, with the sections, symbols, relocations and the unwind tables of the `.cfi_` directives, as a `link.Object`; the same for AArch64's global assembly |
| `asm_vex.nox` | the table of the instructions of AVX, AVX2, FMA, F16C and AVX-512 for `asm.nox` (`find`): of each form, its prefix, map and opcode, the operands it takes, which processor registers and masks it may name, and how much its memory operand's distance counts by |
| `asm_a64.nox` | the instructions of AArch64's global assembly for `asm.nox`: `a64_text.nox`'s, and those that name an address (branches, `adrp`, `:lo12:`, `:got:`, `:tprel_hi12:`...) with their relocations |
| `link.nox` | the linker of Linux programs on x86-64 and AArch64: reads ELF relocatable objects (`read`) and shared libraries (`read_shared`), lays out their sections in three segments, fills in the relocations (the GOT for the thread-local and `GOTPCREL` ones) and writes the executable with its debug information and symbols, static (`link`) or loaded by the dynamic linker (`link_dynamic`: imports, PLT, copy relocations, symbol versions) |
| `link_a64.nox` | AArch64 for `link.nox`: its relocations' values in its instructions, PLT entries, the instructions a Cortex-A53 may run wrongly |
| `in_place.nox` | the file of the program being linked, which the linker writes straight into (`Place`): that of the one built before, on Linux, or a new one, on Windows |
| `relink.nox` | a debug program linked again after an edit (Linux on x86-64, no C library): what is new or elsewhere since the last link written into its file (`again`), by what a record of that link says (`note`, `settle`) |
| `link_inputs.nox` | what the C compiler's link of a program with the C library would read: the linker's command from `cc -###` (`plan`), then its objects, archives, linker scripts and shared libraries in order (`gather`); a Windows program's too, whose objects of the C library's are kept between builds (`gather_kept`) |
| `link_pe.nox` | the linker of Windows programs on x86-64 (`program`): the COFF objects of the program, of MinGW's start-up code and of its libraries (import libraries among them) into one PE file, laid out as GNU ld lays it out, with its imports, base relocations, unwinding table, thread-local data, debug information and symbols |
| `library.nox` | a static library (`--lib`): the program's objects joined into one that keeps only the names given to others (`joined`), in an archive as `ar` writes it (`archive`, on macOS `bsd_archive`) |
| `own_windows.nox` | what a Windows program or DLL that needs no C compiler is linked with instead of MinGW's start-up files and import libraries (`make`): one COFF object, with the table of which procedures the C runtime of Windows has (`KNOWN`), and for a DLL its export table and its entry point |
| `own_macos.nox` | what a macOS program that needs no C compiler is linked with instead of what Apple's tools say (`libraries`): the system's libraries by the names `extern "NAME"` has for them (`SYSTEM`), and what the C library has (`KNOWN`) |
| `link_macho.nox` | the linker of macOS programs on AArch64 (`program`): the Mach-O objects of the program's machine code, those of C files and the names other libraries have into one executable as Apple's linker lays it out, with its stubs, chained fixups, unwinding table, symbols and ad-hoc signature |
| `macos_inputs.nox` | what a macOS program is linked with: the command of Apple's linker from `cc -###` (`plan`), and which of its libraries has each name, from the SDK's `.tbd` files or the library itself (`find`) |
| `macos_object.nox` | a Mach-O object of the C compiler's (`read`) as the machine code's own are: its sections, symbols, relocations and unwinding entries |
| `wasm.nox` | the intermediate form to WebAssembly: which values stay on its stack and which have a local, which small numbers have zeros above them, the blocks and loops its jumps leave |
| `wasm_shape.nox` | the last step of `wasm.nox`: the same code with fewer blocks and jumps (`shape`): `if` and `else` for the blocks that only skip something, one end for a value that is set on several ways |
| `link_wasm.nox` | the linker of WebAssembly programs (`program`): the objects of the program (`elf.nox`'s, with relocations of its own) into one module: the numbers of its types, procedures and places in the table, which of them are the same and kept once, what it imports and exports, the data after the stack, the debug information and the names of the procedures |
| `driver.nox` | `build`, `run`, `test`, `c`, `stack`: options, the C compiler and its flags per mode, extra C and assembly files, libraries, `--lib`/`--shared`, running (with an emulator for another target) |
| **Tools** | |
| `repair.nox` | a file with syntax errors, or with what parses but can't stand (a name declared again, a second `export` list): that set aside, the rest checked as usual |
| `last_text.nox` | the text of each of the program's files as the last check without an error read it (those of a first check in one pack, an edited file's in `checked/`), and from it the declarations of a file that don't parse now |
| `diagnose.nox` | the check of one file as `nox check` and `nox lsp` do it: syntax errors, lint warnings (of the program's own files), the checker's errors and warnings, sorted, without duplicates |
| `is_used.nox` | whether the program uses a procedure with a mistake, told by what each declaration names (`reach.naming`) and the names an earlier check found in pruned branches (`all_used`), when most bodies weren't checked (`diagnose.sure_of_errors`); if it isn't known who uses it, whether a pruned branch may lead to it at all (`never_left_out`) |
| `purple.nox` | the warnings for code taking a `Stream`: calls that block the thread (followed into the library, bodies checked quietly with `Checker.quiet_body`), locks held across a wait, `Stream.blocking()`; run by `diagnose.nox` on the bodies the checker kept |
| `orders.nox` | the warning for Dekker's mistake: an atomic store, then a load of another variable without `.seq_cst` on both or a fence between, when the mirror pair is in the program too; uses `purple.calls_of` for the calls in run order |
| `audit.nox` | `nox audit`: the sites of unchecked features ([safety catalogue](safety.md), section 3), found in the typed bodies |
| `stack.nox` | `nox stack`: the worst-case stack from `main`: the calls read from the preprocessed C (`scan_c`), the frames from `-fstack-usage` (gcc, Clang), the calls through pointers the generator marked; of machine code made here, its own frames and calls (`add_machine`, from `cgen.MachineProc`), all there is when nothing of the program is C |
| `stack_known.nox` | the answers of `builtin.stack_need(f&)` that are known while compiling, kept in the cache from one build to the next |
| `stack_tells.nox` | `nox stack` (`whole`) and the table of `builtin.stack_need` (`table`) for a program all in machine code: what each procedure's code tells of the stack a call needs, kept with the code (`ir.Func.tells`, `link.Object.stacks`) |
| `tdump.nox` | `nox typed`: the typed form of a file's procedures, one node per line (for debugging the back end) |
| **Editors** | |
| `names.nox` | name resolution from the syntax tree alone (`Analysis`): what each identifier refers to, its kind (a semantic token type) and members; works on code that doesn't check, and inside generics |
| `ide.nox` | the editor queries on one version of a file: definition, references, hover, outline, completion, rename |
| `texts.nox` | the text of a source file: the disk's, or what an editor shows of one that isn't saved; and what the system says of a file, with the time that anything of it changed last (`stat`) |
| `importers.nox` | which files of an editor's workspace use which, by the `import(` in their texts, and a few programs that have all of those asked about |
| `lsp.nox` | `nox lsp`: the language server (JSON-RPC on standard input and output, one thread, diagnostics after a pause) |

`lib/builtin.nox` is the Nox part of `import("builtin")`, loaded into
every program: the declarations of the compiler's own procedures (a
declaration without a value), the builtin members of types (`T.size`,
`x.len`, `T.from`), the methods of numbers, and the formatting of
f-strings (`lib/builtin/format.nox`, with Ryu for floats in
`lib/builtin/ryu.nox`).

## Key mechanisms

- **Reading ahead.** `nox check` and the check every build starts with
  read and parse files on every core (a `std.jobs.Pool`, the cores or
  `NOX_NATIVE_THREADS`). As soon as a file is parsed, the files it
  imports at its top level are found and handed to the pool
  (`Program.read_ahead`), each parsed into an arena taken from a shelf
  (`memory.Shelf`: one per job running at once, not one per file, kept
  with the program). The modules are still registered on one thread, in
  the order they always were (`Program.load` waits for a file's parse,
  or does it there when it failed, to say why), so nothing else changes.
  Then each of the program's own files gets the first part of its lint
  (the names it uses, then `lint.file_warnings`), its search for C and
  the names each of its procedure bodies assigns and changes
  (`check.node_names`, which the checker would otherwise work out one
  body after the other) on the pool too (`diagnose.start_scans`), all
  three in one walk of the file's tree (`diagnose.walk_first`), in
  memory dropped once the results are copied. The second part of the lint (`lint.lint_procs`, inside the
  bodies) runs on the pool while the checker runs, and its warnings join
  the others in the same order as before. Once the checker is done, the
  atomic-order lint finds the calls in each body on the pool too
  (`orders.find_apart`), and only the bodies that may call an atomic
  operation are looked at closely on one thread. The language server
  keeps one pool for all its checks. On the 350,000-line benchmark the
  check takes 0.44 s instead of 1.2 s.
- **Lazy declarations.** A top-level declaration is evaluated on first
  use (`Decls.resolve`), so declaration order doesn't matter; its state
  (`decls.State`) is `resolving` while that runs, which is how "depends on
  itself" is found. Top-level statements (`check(...);`) are collected by
  `modules.nox` (`Program.runs`) and always run while compiling.
- **One value type.** Whatever the compiler knows at compile time is a
  `decls.Value`: a type, a module, an integer (`BigInt`, or `typed_int`
  with its type), an exact float, a string, a procedure, a reflected field
  or variant, a union tag, and for the interpreter, cells (`aggregate`,
  `ref`, `slice`). An `Expr` of the typed form carries its `value` when it
  is known; the code generator then writes the constant (`value_code`).
- **Who evaluates what.** `decls.nox` evaluates what needs no procedure:
  imports, namespaces, `using`, type expressions, guards. Anything that
  runs (arithmetic, calls, the body of a type function like `List(T)`)
  goes through `Decls.runner`: the checker types it, `ctrun` runs it.
  `decls.nox` can't import `check.nox` (that would be a cycle), so the
  `Runner` holds procedure pointers and the checker's address as
  `env: usize`; `ctrun.Machine` reaches the checker the same way
  (`body_of`).
- **Expected types.** An expression is checked with the type its context
  expects, when there is one (`Checker.expr(n, expected)`): `.red`,
  `.{ ... }` and literals take it, then the value is converted to it
  (`check_convert.nox`).
- **Placeholders.** `i := 0` gives `i` a placeholder type (`types.Flex`)
  that the first concrete type it meets binds; placeholders that meet
  each other are linked (`Flex.root`), and those never bound become
  `i32` or `f64`. It is one pass: a literal that turns out not to fit is
  reported at the end of the body (`flex_literals`). The code generator
  reads the settled types (`Gen.settle`).
  A literal used where it stands (`[1, 2][i]`, `(a, 2).1`) has nothing to
  meet: it takes its natural type at once (`Checker.natural_type`).
- **Instances.** Each set of compile-time arguments of a procedure is one
  `check.Instance` with its own `ProcDef` and typed body, so nothing in
  the typed form is generic. A type function's results are remembered by
  their arguments (`Decls.instances`), so `List(i32) == List(i32)`.
  Methods declared in `with T: type { ... }` exist for a type when the
  block's guards hold for it; when they don't, the guard's reasons are
  kept (`Decls.guard`, `trail`) for the error message.
  An argument is checked against its parameter's type when it is
  evaluated (`Decls.given`).
- **Nothing without end.** A program can ask for types and instances
  forever: `Decls.enter` counts how deep evaluation is (`MOST_CALLS`
  calls, `modules.DEEPEST` scopes) and `Checker.made_from_here` how many
  instances led to the one asked for. Sizes stop at `types.MOST_ITEMS` and
  `types.MOST_BYTES`, so adding them up can't overflow.
- **Builtin members.** `x.len`, `T.size`, `T.from` are declarations of
  `lib/builtin.nox` (grouped in `with` blocks guarded by kind), named in
  `grammar/types.json` (`members`, `value_members`); a user's field or
  declaration with such a name must be written `@"len"`
  (`decls.builtin_member`).
- **Ambiguous `*`.** The parser can't always tell a postfix `*` from a
  multiplication (`x*(y)`, `x*-y`): it keeps both readings as a `Choice`,
  and the checker checks `x` once (`Checker.probe`) and keeps the
  dereference when it is a pointer.
- **Flow.** `check.Flow` follows definite initialization (`uninit`,
  `touched`, `dead` after `return` and `break`), which local's address
  each pointer holds, and pointers that may be stale (into a container a
  call may move, into a block that ended); branches save and join it
  (`flow_state`, `flow_join`). `Flow.borrows` holds which container a
  local's pointers may be into (`note_borrow`, from the typed value it
  got): a call with an allocator on that container makes them stale
  (`moved_container`), unless its body changes other fields only
  (`after_call.changes`). Threads given a local's address must be
  joined before the procedure returns (`Checker.joins`). The lifetime
  rules of `check_flow.nox` see through one call (`returns_from`: which
  arguments a returned pointer comes from). `Flow.copies` follows pointers
  copied from locals and `Frame.pending` what the `defer`s of a block
  free: a `return` of either, or a read after the free, is an error.
  A body that makes something undefined, or that points into an optional
  or a union and sets one to null or to a variant, is walked once more when
  it is checked (`after_undefined.nox`), typed and in the order it runs: a
  loop's body twice, a block's `defer`s where it ends.
- **Not done here.** `decls.nox` evaluates only part of what a
  declaration can hold, and the compile-time interpreter runs only part
  of what a body can do. What they leave gives `.elsewhere`
  (`decls.elsewhere`, `ctrun.cannot_run`), and the caller does it
  another way: the checker evaluates the global (`Checker.sym`), code
  that can't run while compiling runs at run time, a guard that failed
  inside a type function is reported at the type function's call, an
  argument that needs its parameter's type waits for it (`arg_types`).
  Where nothing does, it is an error.
- **Gaps.** Something the compiler doesn't handle yet gives
  `.unsupported` (`check.unsupported`, `decls.gap`): a build or `nox
  check` reports `FILE:L:C: error: not supported yet`. Nothing catches
  it. With `NOX_GAPS=1` in the environment, each gap prints where in the
  compiler it came from (`gap L:C at compiler/FILE:LINE`), and so does
  each stop of the interpreter (`ct L:C at ...`). Over the repository's
  Nox files there are no gaps.
- **Recovery** (`nox check`, the editor). With `Checker.recover` set, an
  error ends its statement, not the procedure (`Checker.kept` records
  it). A local whose declaration failed is a `poison` binding, and a
  failed top-level declaration is `poisoned`: their uses give `.cascade`,
  which is never shown. No warning is given on a line that failed.
- **What doesn't parse** is set aside, declaration by declaration
  (`repair.nox`; one begins with a name or a keyword in the first column):
  a missing `}` is written where the lines' indentation says, a `;` at the
  end of a line that lacks one, one or two lines are taken out (a line
  that was to begin a block is taken for one), or the declaration is, with
  one error. The parser says where a line ends too early at the end of that
  line (`Parser.goes_on`, `Parser.unfinished`), not in the one after it,
  which it would have taken for the rest of it. What follows from a mistake
  isn't said (`Repaired.explains`): that a name declared there is missing,
  or that a variable read there is unused.
  A declaration whose first line doesn't parse stands as it was at the last
  check without an error (`last_text.nox`), after the last line of the
  file, so that the others stay on their lines: what uses it is neither
  checked again nor reported while that line is typed.
  That takes some hundred parses at times, so it ends once it has read
  32 MB in all (`Tries`), and what is wrong with a file is found out once,
  not for each import of it (`Program.broken`).
  Bytes that aren't UTF-8 are read as U+FFFD (`repair.readable`): the first
  is an error, and nothing else is said of the lines that have some.
- **Notes for editors.** With `Checker.names` set, the checker records
  what each name of the file open there (`Checker.noted`) stands for
  (`check.NameNote`: the declaration, past aliases, inside generic
  instances, with its value). Hover and definition use these notes
  (`ide.nox`), and fall back on `names.nox` where the checker didn't go.
- **What the language server keeps.** A check in the editor skips what
  didn't change, as `nox check` does (*Checked only when changed*,
  below), in the open file too. Asked for a name in a body it skipped,
  the server checks that one after all (`diagnose.check_at`), and in a
  generic procedure, the instances of it that the program uses
  (`diagnose.check_made`, from the list in the check record), or
  everything if it can't tell of all (`Ide.notes_on`). Of several
  instances the one used first is shown (`Ide.sooner`), whichever was
  checked first. The record for the next check is written once
  the editor has the errors (`Ide.keep`). `names.nox` reads the files a
  document imports itself; each is split into tokens and parsed once,
  without the bodies of its procedures, for every version of every
  document (`Kept`), until it changes (told by its size and time where
  those can tell) and no open document uses it (`sweep`). The names of
  the library are found once for all (`Library`): its entities and
  tables are `shared`, and no document's analysis changes them. A file of
  lib/ is analyzed without it, and so is one that adds a method to a type
  of the library, or imports one that does (`adding`). What each name of
  the document stands for is noted at its token (`Tok.e`). The colors
  are sent as what is different from those the editor has
  (`on_semantic_tokens`), and the memory of a document's version is used
  again for the next one (`Server.spare`).
- **Who calls a procedure.** The files that may are those with a call of
  its name whose imports lead to its file (`importers.nox`). A few
  programs are chosen that have them all, and each is checked once
  (`Ide.calling`) for what the callee of every call of that name is, in
  whichever file (`Checker.calls`, by module; a call in a generic
  procedure too); its bodies elsewhere aren't noted. `Ide.part` asks about
  one of those files. Who calls `List.append` in the compiler's own
  folder, 1,500 procedures in 180 files, takes 1.5 s, and most answers 0.1.
- **The names of the workspace.** Those declared in each file are kept
  while its text stays the same (`Listed`, by a hash of it), and new ones
  found on all cores: a letter typed in the search takes 6 ms in a folder
  of 1,700 files.
- **What isn't saved.** An open document whose text isn't the one on the
  disk has that text for every check and analysis in the server
  (`texts.nox`: `lsp.tell` says so, all that reads a source file asks
  there).
- **Files that change.** When a file is saved, or the editor says that one
  changed (`workspace/didChangeWatchedFiles`, which the server asks for),
  what is known of an open document goes if its check or its analysis read
  that file, or looked for it (`Ide.outdated`), and it is checked again: one
  document at a time, those being edited first, answering in between
  (`Server.look_again`, `check_next`). So it does half a second after an open
  document that it uses was checked with a new text (`Ide.read_otherwise`),
  or two seconds if that doesn't parse. Each open document is a program of
  its own. Of one whose check found much (128 MB: a first check) and left a
  record, all is given back at once and found again with the record when it
  is asked for; and so is that of the documents not used for longest, while
  all hold more than 1 GB (`Server.make_room`).
- **The C file.** In order: `prelude.c`, the types (forward typedefs,
  then definitions in dependency order, each followed by a
  `_Static_assert` of the size and alignment `types.nox` computed), the C
  functions and variables used, global assembly, string literals,
  prototypes, globals, the procedures, `main`. Locals are declared at the
  top of their C function. The address of a literal known whole at
  compile time is a `static const` object (`Gen.static_literal`; the
  checker decides which, `Checker.constant_literal`). An f-string with
  run-time values becomes a static formatting function (`nox_fsN`) and a
  struct of its values (`struct nox_fenvN`), one for the f-strings whose
  C is alike; the formatting itself is the Nox code of
  `lib/builtin/format.nox`. A value goes to its `write` with the
  specifier parsed; text and plain integers without one go to
  `write_bytes`, `write_signed` and `write_unsigned`
  (`Gen.plain_writer`), so that a program that writes nothing else has
  none of the code for the rest.
- **What a table names and nothing reads.** A program has the procedures
  it reaches from `main`, and the constant of an interface (`VTable{
  .read = file_read&, ... }`) names all of its procedures: a program that
  reads one file would have std.Stream's sockets, name lookups and
  processes, too. So a procedure in a global's data, as a field of a
  struct (one declared at the top level of a module, with no layout
  promised to C), is held back until some code reads that field
  (`entries.nox`), and if none does, its place has the address of a
  procedure that traps (`nox_unread`). What reads a field: a member,
  destructuring, `==`, and whatever may show the struct's bytes (a
  pointer to it converted to another type's or to a number, a bitcast, a
  member of a C union, a C function given it). Machine code replayed from
  the cache asks for what it read again, as an event of its own
  (`reuse.nox`). A library, a program that exports procedures to C, and
  `--coverage` have them all. examples/wordfreq.nox came out 40% smaller
  in a debug build and 30% in an optimized one, which takes a third less
  time.
- **C names that stay put.** No name in the C is numbered in the order
  the compiler met things, so that an edit renames nothing outside what
  it changed: a type's number is a hash of what it is (its kind, name and
  module, and for one that isn't declared at the top level of its module
  its fields' types two levels down, `Gen.type_number`), a string
  literal's, an f-string's and a constant object's of their contents, an
  instance of a generic procedure's (or a method of an instance of a type
  function, or a procedure literal) of its declaration (module, name and,
  in a body, its place there: `Gen.declaration_key`, never a line of the
  file) and compile-time arguments (`Gen.proc_key`), and a temporary's
  counts within its procedure. Two things that come out
  alike take the next number. A procedure declared at the top level is
  `f_` and its name, a method `f_`, its type's name and its own
  (`f_Checker_expr`), and one inside a body has the name of that
  procedure too (`f_Checker_expr_proc` where it has none).
- **Less C in debug builds.** The C of a debug build, which gcc compiles
  at `-O0`, writes less where the same thing comes back often: a checked
  `+ - * / %` of an integer type C has is a call of the prelude's
  operation for that type (`nox_add_int64_t(a, b, "file:line:col")`,
  `NOX_ARITH`) rather than the check written out, and an index into a
  slice whose code has no effect reads it twice rather than keeping it in
  a temporary (`Gen.checked_op`, `Gen.read_twice`): gcc compiles
  arithmetic-heavy code a quarter faster, other code 5 to 15% faster.
  Optimizing builds keep the C as it was: there it gains nothing.
- **C that is quick to optimize.** gcc's time in an optimized build
  follows the number of statements it is given, before its own passes
  remove any, so what every procedure repeats is written with as few as
  do the job. A `for` loop is a C loop that counts up to its number of
  passes, worked out once before it (`LoopParts`), with a range's item
  made from the count; only a range whose number of passes may not fit
  (64-bit with `..=`, 128-bit) stops at its last item instead. Whether an
  optional or a union that keeps its variant in a niche holds a variant
  is one comparison of what is stored (`Gen.holds`), not a call that
  works out which it is. A `return` whose result is known to be `.ok`
  tests for no error to trace, and `try` with one error has no `switch`.
  And a procedure's `defer`s are written once, at its end, each at a
  label that goes on to the one before it (`write_exits`): a `return`
  stores its value and jumps to the last one met so far, where it used to
  repeat them all. The `defer`s of a block left by its end, `break` or
  `continue` are still written there. The compiler's own C became an
  eighth shorter, gcc's time a tenth less, and the program 5 to 10%
  faster. (One shared exit for the errors of every `try`, too, made gcc
  slower: a long list of ways into one place costs it more than the few
  statements each has.)
- **Several C files.** A program's C is also written as several files
  the C compiler compiles side by side (`cgen_units.nox`, `Gen.units`,
  from the one file's parts, which the generator marks as it writes
  them: `Gen.note`). The first file (`NOX_UNIT_MAIN`) has the data, the
  string literals, the helpers that keep tables, `main` and what the
  prelude defines once (`NOX_ONCE`, `NOX_SHARED`); each of the others
  the procedures of some modules. In a large program a file has about a
  megabyte of C; in a smaller one a half, a quarter... of that, down to
  32 KB, so that there are 6 to 12 files (hello world has two; a program
  with less C, or with `-O small` one that isn't large, is one file; so
  is one for a microcontroller but in a debug build, `splits_c`, whose
  files share one copy of the prelude's checks: `NOX_HELPER`). A module
  stays in the file
  it was in at the last build (the cache keeps where each went,
  `c-units/`; a module larger than a file goes procedure by procedure),
  so an edit doesn't move the others, and the files are made afresh only
  when they grow too uneven. Every file starts with the prelude and then
  declares only what its C names (found by scanning it for names): the
  types, the prototypes of other files' procedures (`NOX_LOCAL` is then
  a hidden symbol rather than `static`, prelude.c's `NOX_UNITS`), the
  string literals and data it reads. A procedure no other file names is
  `static`; the helpers (f-strings, equality) and, in an optimized
  build, the small procedures that are only called (never their address
  taken) are copied, `static`, into each file that calls them, and a
  larger one (up to 8 KB of C) into the one other file that calls it
  inside a `for` loop, so gcc can still inline them (1.5 MB in all at
  most, those called from the file's own procedures first: in a program
  of small procedures, the file with what calls them all would have a
  copy of the program). The driver's `compile_units` runs one C compiler
  per core, the largest file first, and keeps each object in the cache,
  so a file whose C is unchanged isn't compiled again. The names each
  part has, where each goes and the files' text are worked out on every
  core (`crew.nox`), and the text of the one file isn't put together
  when there are several (`nox c` still writes it).
- **Small files after an edit.** gcc takes about 10 s to optimize a
  megabyte of C, so in an optimized build an edit should change as
  little C as possible. A procedure whose C isn't what it was at the
  last build (`c-units/` has a hash of each one's) moves to a file of
  edited ones, with those around it in its module (`move_edited`, an
  eighth of a file at most, 32 KB in a smaller program, and only when no
  more than that changed): the first edit compiles the file it leaves
  again, too, the next ones only the small file. When that is full
  (twice that) it stays as it is, and another starts. A line added moves
  everything below it, so the places that checks, `try` and
  `builtin.caller_location()` name (`"src/main.nox:3:7"`) aren't in the
  procedures' C but in one more C file, a table for each declaration
  (`place_tables`: `nox_at_N[2]`, all rows as wide): only that file,
  which has no code, changes. A table holds the places of the checks gcc
  removes, too, which made programs of a few thousand lines 20 to 60%
  larger. So below two megabytes of C, a module keeps its places in its
  C until it is edited (`moved_tables`; `c-units/` has the first place
  of each declaration): a program built from nothing, a release, is 10
  to 20% larger than from one file, for the small procedures that
  several files have a copy of. And everything a file declares or
  defines is written in the order of the names, so what the generator
  comes to in another order is the same C.
- **Numbers C may lack.** An integer stored in 128 bits (`u128`, `i128`,
  `u100`...) never meets a C operator: the generated C calls the
  prelude's `nox_u128_add`, `nox_i128_lt`, `nox_u128_from_f64`...
  (`Gen.wide_of`, `Gen.wide_arith`, `Gen.number_to`), which are C's
  operators where the C compiler has `__int128` or `_BitInt(128)`, and
  functions over two 64-bit halves where it hasn't (GCC on 32-bit
  processors; `-DNOX_SOFT_128` forces them). The halves are a struct, so
  a place that forgets the prelude doesn't compile with them;
  tests/lang/wide_integers.nox runs both ways (`// also:`). `f16` is
  `nox_f16` (C's `_Float16`, or its 16 bits), computed in `float`.
- **Run-time checks and traces.** In `debug` and `safe` builds
  (`Gen.safe`, `Gen.traces`), arithmetic, indexing, unwrapping and
  conversions are checked, and `try` and the return of an error push
  their location on the error return trace (`nox_trace_push`); a call
  whose error isn't `try`'d restores the trace's length.
- **Layouts.** Plain structs are laid out by alignment (fields sorted),
  `struct.ordered` and `struct.packed` in declaration order; optionals
  and unions use a niche (a bit pattern their payload never has) when
  there is one. Literals and reflection always use declaration order.
  In an optimized build the C code names the padding of a plain struct,
  a tuple and an optional (`uint8_t nox_pad2[6];`, `Gen.gaps`): a union
  may keep another payload there, and gcc before 15.2 loses some of its
  bytes otherwise (gcc bug 117423).

## The native code generator

The native code generator (`--backend native`: `build`, `run`, `test`
and `stack`, for x86-64 Linux and Windows and AArch64 Linux and macOS
so far, and the default there, `driver.backend_for`; also kernels,
WebAssembly and Arm microcontrollers, see their parts at the end)
makes machine code itself, without the C compiler. It is built in stages
([history](history.md#after-self-hosting)). Stage 2 made every procedure of the
suite and of the compiler machine code; stage 3 made that code as fast
as gcc's `-O0` build of it and the build quick (the compiler builds in
1.5 s, 26 s through C at `-O0`); stage 4 gave it debug information;
stage 5 builds a Linux program that uses no C without the C library and
without the C compiler, with std's start-up code, its own assembler and
its own linker.

- **Hybrid.** `Gen.write_proc` offers each procedure to `lower.try_proc`
  first. When the lowering handles everything in it, the procedure
  becomes machine code in one object file (`lower.Native`, written by
  `elf.nox`); otherwise it is written in C as before, and the reason is
  counted. Both sides use C's calling convention, so each calls the
  other, and the C compiler's linker joins the C and the object. The C
  file keeps the rest of the runtime (`prelude.c`: the crash handler,
  `main`'s start-up), and declares only the procedures of the object
  that this C names (`Gen.declare_native`). A program whose procedures
  are all machine code has no C file (see "Linking it itself" and "No C
  file with the C library" below).
  An f-string's procedure is machine code too (`Lower.format_runner`,
  from the pieces `Gen.format_run_of` lists), written after the first
  procedure that uses it, and shared by all that write the same: it is
  found and named by what it writes (`reuse.format_who`: texts, types by
  what they are, specifiers). With `--backend native` the C file's procedures are
  `NOX_HIDDEN` (hidden visibility) instead of `static`, so that the
  object reaches them.
- **Data.** The object holds the globals too, and every object a
  constant needs (what a pointer known while compiling points to, a
  slice's items, a literal whose address is taken): `lower.write_data`
  lays out the value as C does (`Lower.data_into`, the bytes
  `Lower.constant_into` would store, and the addresses in them as
  relocations), into `.data`, `.rodata`, `.data.rel.ro`, `.bss`, a
  thread's `.tdata` or `.tbss`, or the section a `linksection` names.
  The C file only declares them (`extern NOX_HIDDEN`, `Gen.global_name`,
  `Gen.static_object`, `Gen.literal_object`), and defines one itself
  only if the writer can't (`NOX_NATIVE_REPORT` says why;
  `NOX_NATIVE_DATA=0` keeps them all in C). Their symbols are named, and
  become the module's only when the object is written
  (`Native.place_globals`), so a procedure that goes back to C takes
  none of them with it. Likewise the procedures the lowering asks for
  rather than calling the C file's helpers (`==` of values in memory:
  `Native.equal_proc`; a `Format` of a string or of a value:
  `run_str_sym`, `format_value_name`) are written at the end
  (`lower.finish`).
- **Lowering.** `lower.nox` walks the typed form as the C generator
  does. Each local has a stack slot; numbers and pointers are values
  (`ir.Val`), and structs, arrays, slices and unions stay in memory,
  moved by `copy`. Operands are evaluated left to right, and each
  run-time check is the C backend's: the same condition, message and
  location, so a program panics the same way built either way (the
  locations, one after another in one constant: `Native.locs`). A field
  of a packed struct that doesn't fill whole bytes is read and written
  through the bytes it spans (`BitField`), and a volatile register (a
  packed struct of 1, 2, 4 or 8 bytes) in one access; a large
  `[x].repeat(n)` is a loop. `place* = S{ .. }` works out the values
  first and then stores them in place (`Lower.over`), where a field is
  left `undefined` or an array repeats one item: a copy of such a struct
  could be larger than the stack. A procedure goes to C whole: what its
  lowering added to the object (symbols, data) is taken back
  (`Native.mark`, `Native.undo`).
- **Unreachable code.** Before its machine code is made, a procedure's
  blocks that no path reaches (code after a `return`, the branch a
  constant condition never takes) are emptied (`ir.Func.drop_unreached`),
  as gcc drops them even at `-O0`: such code may call what the target
  lacks, as std's `errno_location` does past its `return` for Windows.
- **Windows.** For x86-64 Windows (`ir.Module.for_windows`) the machine
  code follows Windows' calling convention (`x64.nox`, `Gen.win_call`,
  `Gen.win_params`, `Gen.win_ret`): four arguments in registers by
  position, 32 bytes above the return address for the callee to keep
  them in, an aggregate of 1, 2, 4 or 8 bytes (and an `f16`) in an
  integer register, any other aggregate and an `i128`, `f80` or `f128`
  by the address of a copy, results back the same way, an `i128` in
  `xmm0`, an `f80` or `f128` in memory the caller gives, as MinGW's gcc
  does. A procedure saves `rsi` and `rdi` too (the copies use them),
  keeps the room its calls need at the bottom of its frame (no `sub
  rsp` around a call), and calls `___chkstk_ms` for a frame of a page or
  more, which Windows grows a page at a time. `coff.nox` writes the
  object (COFF, not ELF), with Windows' unwinding tables (`.pdata`,
  `.xdata`, `Gen.unwind_info`: the registers saved at the top of the
  frame, `rbp` the frame register, so that exceptions, `longjmp`, stack
  traces and debuggers go through machine code) and the DWARF call frame
  rules in `.debug_frame` for gdb. Data defined elsewhere is reached
  through a pointer to it (`.refptr.NAME`, as gcc does), which MinGW's
  start-up code fills in for a DLL's. A thread's globals are the image's
  thread-local data (`.tls$NOX`, between what MinGW's start-up code has in
  `.tls` and `.tls$ZZZ`): a thread's own is in the block that number
  `_tls_index` of the pointers at `gs:[0x58]` says
  (`Asm.win_tls_address`), and C reaches it the same way (`prelude.c`,
  `nox_own_thread`), since gcc 13 emulates `_Thread_local`. One the C file
  defines (it is aligned to more than 16, or has a value the data writer
  doesn't know) stays the C compiler's business: machine code asks a
  procedure of that file where it is (`Native.kept_by_c`,
  `Native.tls_address`). `winapi` and `stdcall` are C's calling convention
  there. Around inline assembly `xmm6` to `xmm15`, which calls keep there,
  are saved too if the text takes them (`Gen.asm_keep`).
- **AArch64.** For AArch64 Linux (`ir.Module.aarch64`) `a64.nox` makes
  the machine code from the same intermediate form, and `a64_asm.nox`
  encodes it into the buffer, labels and relocations of `x64_asm.nox`
  (the relocations AArch64 adds: `call26`, `page21`, `lo12` and their
  GOT forms). Calls follow AAPCS64 (`lay_out`): integers in `x0` to
  `x7` and floats in `v0` to `v7`, each counted apart; an aggregate of
  one to four floats of one type (an HFA) in as many vector registers;
  any other aggregate of up to 16 bytes in one or two integer
  registers, an `i128` in an even pair; a bigger one by the address of a
  copy; a result in memory through `x8`; checked against gcc on every
  kind of argument and result. A procedure keeps `x29` as its frame
  pointer and `sp` fixed after the prologue, with the room its calls
  need at the bottom of the frame; values get `x19` to `x28`, and it
  computes in `x9` to `x15` and `x17` (`x16` is the assembler's: an
  offset no instruction holds goes through it). (Optimized code uses
  every register: "Optimized builds".) A branch that can't
  reach (a conditional one goes 1 MB) makes the procedure again with the
  long forms (`a64.compile`). `elf.nox` writes the object for AArch64
  (its relocations, the call frame rules of `x29` and `x30`). A thread's
  own variable is at a distance from the thread pointer, `tpidr_el0`,
  that the linker writes into two `add`s (`Enc.tls_addr`), a C library's
  at one read from the global offset table; on macOS the machine code
  asks a procedure for it (below), and in a shared library for Linux it
  is reached through C (`ir.Module.tls_via_c`).
  Inline assembly becomes machine code too (`a64.Gen.assembly`): its text
  through `a64_text.nox`, a small assembler of the instructions such text
  has (scalar ones, and vectors of integers with AES's and SHA's); a
  procedure whose text has another, or names a symbol, stays C.
  `link.nox` links the program (`link_a64.nox`: AArch64's relocations,
  its PLT entries, and the Cortex-A53's fault, whose instructions it
  moves away as GNU ld does). A debug build runs under
  `qemu-aarch64` in the suite (`tests/run.nox`, case "aarch64-linux"; an
  `-O safe` one in "aarch64-linux, with -O safe"),
  and the compiler built this way writes the same C for itself as the
  x86-64 one.
- **macOS.** On Apple's AArch64 (`ir.Module.macos`) the calls follow
  Apple's variant of AAPCS64 (`ir.Module.apple`, `a64.lay_out`, checked
  against clang): an `i128` or an aggregate aligned to 16 takes the next
  two integer registers, not an even pair; a scalar past the registers
  takes its own size on the stack (an `i8` or `i16`, widened to 32 bits
  as C's caller does, its 1 or 2 bytes: `ir.Arg.bytes`), a float
  aggregate its own size; each `...` argument of a C variadic function
  goes on the stack in 8 bytes; an `f128` is passed as the 16-byte
  struct C has for it there (no 128-bit float). The callee-saved
  registers sit in pairs right below the frame record (as in all AArch64
  frames but those of optimized Linux programs), so Apple's compact
  unwinding encoding describes every frame (`UNWIND_ARM64_MODE_FRAME`
  and the pairs, `Compiled.unwind`). `macho.nox` writes the object: one
  segment, `__text`, `__TEXT,__const` (read-only data without
  addresses), `__DATA,__const` (with them: the dynamic linker moves
  them), `__data`, `__bss`, `__LD,__compact_unwind` (`object`, in
  `link.nox`'s terms, as units are kept, and `file_of`, its file);
  symbols get C's `_`; an instruction's relocation keeps its addend in
  an `ADDEND` entry (24 bits: `a64.Gen.sym_ptr` adds a bigger offset
  itself). No debug information yet, and a procedure or global in a
  section of its own stays C (Mach-O names a segment too).
  `tests/lang/c_abi.nox` checks each kind of argument and result against
  the C compiler, both ways, on every system. A thread's own variable
  has three parts there, as clang writes it: its first value
  (`__thread_data`, or `__thread_bss` for zeros), a descriptor of three
  words in `__thread_vars` (`__tlv_bootstrap`, which the dynamic linker
  replaces, and where the first value is), and what asks: the procedure
  in the descriptor's first word, called with the descriptor's address,
  gives the variable's. It keeps all registers but `x0`, `x16` and
  `x17`, but the code generator treats it as any call: `macho.nox`
  writes a procedure of four instructions for each variable
  (`nox_tls_NAME`, `ir.Data.asks`), so `a64.nox` and the register
  allocator know nothing of it. `NOX_APPLE_CALLS=1` gives
  a program for AArch64 Linux macOS's calls: the suite runs those that
  need no C under QEMU, optimized, so most of this is tested without a
  Mac.
- **Registers.** `regalloc.nox` decides where each value lives. A
  constant, or the address of a slot or a symbol plus a constant
  offset, is kept nowhere: it is made where it is used, and folded into
  the instruction (`[rbp-24]`, `[rip+x]`, `[rbx+16]`, an immediate). The
  other numbers and pointers get a register by linear scan over their
  live ranges (a value used in other blocks than its own lives through
  every block between those and the block that makes it, found by
  walking back from each block that uses it: as each value is made
  once, that costs the blocks it lives in, not blocks × values), in the
  registers a call keeps (`rbx`, `r12` to `r15`), so nothing is saved
  around calls;
  when none is free, the range that ends last goes to the frame. Locals
  stay in their slots for now.
- **Debug code kept short.** A procedure that isn't optimized is made by
  `x64.nox`, instruction after instruction, but in few bytes: a program
  with less code links, loads and runs faster. Its arithmetic, loads,
  stores and small copies are written by what an optimized one uses
  (`x64_opt.quick`), in the registers their values are in. Its blocks
  are in the order they were written in (`Func.in_order`), so that most
  go on in the next one, those that only jump have no code
  (`Gen.goes`), and it has one end, on the line of its `}`, that every
  `return` jumps to (`Gen.leave`). Temporaries whose addresses go
  nowhere share a place in the frame when one is done with before the
  other is written (`regalloc.share`; a variable has its own,
  `Slot.own`, where a debugger finds it), and the places reached most
  for their size are nearest to `rbp` (`Gen.nearest`), where an
  instruction names them with 1 byte and not 4. A copy of less than 32
  bytes goes 8 bytes at a time: one load of 16 bytes waits when two
  stores wrote them just before. Before all that `lean.nox` takes out
  what lowering does twice: it writes each value into memory of its own,
  so that nothing changes it until it is used, and `lean` reads one that
  is only passed, returned or copied on where it was copied from, if no
  instruction in between may write there (`Lean.writes`: a call may
  write to every place whose address was given away, `Slot.shared`). A
  text (its address and its length) put together for one argument goes
  into its registers right away (`ir.Arg.vals`), and memory that is
  written whole isn't filled with zeros first. A load used once, by the
  comparison or the sum after it, is part of that instruction
  (`Gen.folds`), and one of what was just stored takes it from the
  register, on the same line of the source (`x64_asm.Stored`).
- **On every core.** Lowering is one thread's work: it asks the
  checker's types and the C backend's names, which change as it goes.
  Making the machine code of a lowered procedure needs only its
  intermediate form and the module's symbols, so once the procedure is
  known to become machine code it waits (`Native.compile`, `Made.later`)
  and every 250 procedures written the waiting ones are handed to
  threads (`Native.hand_out`), as many as there are cores less the one
  lowering (`NOX_NATIVE_THREADS=N` sets them), each taking the next
  procedure and making it in memory of its own, while the next 250
  are lowered; they are placed when those are handed out in turn
  (`Native.take_back`), and the last batch is made by every core at
  once (`Native.flush`, `Native.make_later`). A batch of a few, and any
  while copies of the compiler take every core (below), is made by the
  lowering thread itself: a new thread would only wait for a core. The
  object then gets each
  procedure's code in the order they were written (`Native.place`), the
  same bytes whatever the threads did when, and however many there are:
  with one, the code waits all the same, and the threads read the
  module's symbols as they were when their batch was handed out (a
  copy), as which procedures are defined when a procedure is made
  decides whether it reaches them directly or through the GOT
  (`x64.nox`, `Gen.near`). A
  procedure whose machine code might still fail (`x64.may_fail`: inline
  assembly, which also adds symbols, 128-bit integers, `f80`, a frame or
  a call's arguments near 2 GB) is made at once instead, so that it can
  still go to C.
- **Memory.** What a procedure needs only while it is written (its
  lowering, its intermediate form, its machine code before it goes in
  the object) is in memory of its own (`Native.ir`, and the threads'),
  freed with the batch once its code is in the object
  (`Native.take_back`, `Native.flush`), so a build holds two batches' at
  a time (the one being lowered, the one whose code the threads make):
  the 350,000-line program needs 0.9 GB instead of 1.85 GB. An optimized
  program is one batch: there, what asking again uses for each procedure
  kept from the last build is freed before the next (`Native.asks_from`).
  What outlives the procedure is copied where
  it is kept: a symbol's name (`ir.Module.sym`), a constant's bytes
  (`Native.data`), a note for `NOX_NATIVE_REPORT`, the debug lines and
  names (`Native.place`).
- **Reused between builds.** A build with `--backend native` and a
  cache keeps each procedure it lowers (one declared at a module's top
  level or attached to a type there, an instance of a generic one, or
  a procedure written inside either, a closure too) in the cache's
  `lowered/` files, one per module (an
  instance in its generic procedure's, `reuse.nox`), and the next build
  reads the intermediate form back
  instead of lowering the procedure again when nothing it may depend on
  changed. Lowering asks the build for names and symbols as it goes, and
  the answers depend on what was asked before (a symbol's number, an
  f-string procedure's `nox_fsK`, the debug type's index), so each such
  question is a request (lower.nox: `reuse.begin`, `heard`, `leave`
  around it): it is recorded with how to find what it named again (a
  procedure, type or global by what it is, `identity.nox`: by its module
  and name, after the namespaces it is in (`gl.ERROR`,
  `decls.named_in_module`), an instance by its generic procedure and
  arguments, a type
  a type function made by that function and its arguments; else by its
  place in the list of those its body names, `Walked`), and asked again
  in the same
  order when the procedure is reused, its answers replacing the old ones
  in the intermediate form. A type or procedure is kept as its
  description's bytes with their length, so a build finds each
  different one once (`reuse.found_type`, `found_proc`), until a struct
  or union is made (one found by its module and name may not be the
  only one then); the result's type is kept that way too, so a reused
  procedure's signature isn't worked out. A request whose answer is
  already recorded for the procedure and changes nothing when asked
  again (the same procedure's name, the same string, the panic
  procedure: each check of a body asks for its file's name and the
  panic) is recorded once, so a reused procedure asks it once. The build's state is counted before and
  after each request (`reuse.state`, its counts weighed into one
  number): if lowering changed anything between requests (it made an
  instance, a C helper), the procedure isn't kept.
  So a build that reuses procedures makes the same object, byte for
  byte, as one that lowers them all (NOX_REUSE=0 turns reuse off,
  NOX_REUSE_REPORT=1 says what was reused and why the rest wasn't).
  What a procedure may depend on is its own text, and what the
  declarations it names say, in whichever module, and those name in turn
  (`reach.nox`, below). What a declaration says is its text, without the
  body of a procedure that nothing but a call reads (not run while
  compiling, not inline, with a declared result, and if it is generic without
  a guard), and not where it is. Editing a body, adding a line or a
  declaration changes only its own module's key; editing a struct or a
  procedure's parameters those of the modules that name it, or what names it.
  The library, which no edit changes, is taken by module: what the modules
  seen (imports, theirs, and those attaching to a type of theirs) show
  (`reuse.interface_of`), the text of what they export and of what that names
  in turn. What is lowered from another module's text
  names no place there: a default (an argument's, a field's) is checked
  at the place of the call or literal that leaves it out
  (`Checker.default_at`), and a module with a value that says where it is
  written (`builtin.caller_location()`: `Checker.tell_places`) shows all
  of its text, as one with a GPU kernel does. (A field's default is
  checked with the literals that leave it out, `Checker.default_works`, so
  that what it runs and where it says it is are known by then; and again
  where such a literal is lowered: a procedure isn't kept that tells a
  place only there, `Checker.told_in`.) An instance's entry holds
  also what the modules its description names show, and what the
  declarations it names there say that not every module sees (a file may
  give a type of its own that it doesn't show, or a closure of one of its
  bodies: that declaration, those attached to it, and those they name,
  `pieces.Table`, `Store.said`), so it is found only
  while they say the same, though others of the file were edited or are
  new. A kept unit has the same of all its procedures (`whole.open`). (A
  module the program loaded after the cache was
  opened, `lib/builtin.nox` or a C header first used while lowering,
  shows its text: `Store.shows_of`). The object of a literal whose
  address is taken is kept by its bytes, and the constant bytes it
  points at, when it names no symbol (`Lower.literal_data`): a field's
  default (`[]&`) is another body's node. The check of such a default is
  not asked again (`reuse.unheard`): all it changes is which instances
  there are, and one it calls (`mem.empty(T)`) is made when the step
  that names it comes (`reuse.named_by`). Each kept procedure keeps its
  machine code too, once made (`keep_code`: the code, its relocations
  against the procedure's own symbols and places, its lines, its
  variables' locations and its unwind information), and a build that
  reuses the procedure takes that code (`Cached`) instead of making it,
  reading only the head of the intermediate form. Whether machine code
  reaches a symbol directly or through the global offset table depends
  on what is defined when it is made (`ir.Module.near`), so when this
  build would make the code (at once, or with its batch: `Native.settle`)
  each relocation is checked against what `near` says then; if one
  differs, the intermediate form is read in full and the code made from
  it, as a build that reuses nothing would. The intermediate form is
  written with the code too, on the thread that makes it (`keep_form`),
  not on the one lowering every procedure. A debug build for a whole
  program of machine code keeps the code without that form
  (`code_alone`), which only a relocation that differs would need: the
  procedure is then lowered again (`still_fits`). Its cache is a quarter
  smaller for it.
- **After a mistake of the compiler.** What was kept can have led to it, and
  would lead to it again at every build. So when the compiler panics or
  crashes (a bad memory access, a stack overflow), it writes
  `NAME-crashed` into `checked/` for the program it was at
  (`crashed.nox`), and what that file holds is part of the names of the
  program's records and machine code from then on (`crashed.word`): the
  next build starts from nothing, and those after it use what that one
  keeps. The message says that it is the compiler's mistake and where to
  report it. `NOX_STOP=panic`, `access` or `overflow` stops the compiler
  that way once it has read what was kept, for the tests.
- **Checked only when changed.** Such a build, `nox check` and the
  language server keep, in the cache's
  `checked/`, what the check found of each of the program's own
  modules (`unchanged.nox`): a key made as the lowered procedures' are,
  whether checking its bodies or linting its text said anything, whether
  it uses C, what the lints that read bodies across the program found in
  it (below); and the imports the
  check met, the procedures it ran while compiling (by name), the files
  it read. The next check of the same program for the same target and
  options doesn't lint a file whose text is the same and found nothing
  then, and doesn't check the bodies of a module whose key is the same
  and whose check said nothing: a body is checked when lowering needs it
  (`lower.body_of`, a procedure not reused), as the library's are. What
  a skipped body would have met is taken from the record: its imports
  (edges of the keys), the procedures it ran (read, so their bodies
  count in what their modules show), the files it read (each must be as
  it was, and is noted as this build's, `inputs.nox`). A check that finds
  an error must still say what a whole check says, which leaves out the
  errors of procedures only pruned code names, and of what is in a
  namespace only such code names (`diagnose.held_errors`).
  So whatever it has something to say about must be used by a body it
  did check (`diagnose.sure_of_errors`), or by one that is used, as what
  the declarations of the program name shows: the record also has the
  names in pruned branches, by module, and any other name stands in code
  that is compiled, so that the names each declaration was noted to have
  (`reach.naming`, from the record) lead from a procedure to those that
  name it, up to a method, a test, `main`, a value of the top level or one
  known to be used (`is_used.nox`). Only for a procedure that none names
  are the texts searched. What isn't used that way, but only by pruned
  code, or by nothing, is told as `held_errors` does, from the bodies
  that have its name in their texts and those that have theirs
  (`diagnose.left_out`): only these are checked, at most 60. A
  namespace is looked for by its name, and by those of what it has
  only if it isn't left out.
  Otherwise it looks at what the modules it skipped declare, which may
  name it, and at last checks the bodies too.
  The declarations of a module whose key is the same (types,
  globals, statements run while compiling) aren't looked at either, if
  the check said nothing of them: they are when something needs one, as
  the library's. Of an edited file only the bodies the edit may have
  changed the meaning of are checked: the record has a key of each of
  its declarations (its text, and that of all it names, below), and a
  body whose key is there, on whatever lines, says nothing again. (Not
  when a value that says where it is written, `builtin.caller_location()`
  but for a parameter's default, is on other lines now.) A check whose files
  start or stop using C skips nothing. One that found a mistake (or a
  build that stopped at it) leaves a record too, beside the last one
  without a mistake, if it had to look at much of the program
  (`Plan.worth_it`: at an eighth), so that a program that never was
  without one, or was edited in many places since, isn't checked whole
  each time: what was said is put down to the body it was said of
  (`check.Span`), or to the instance of a generic procedure (`made.nox`
  `Made.bad`), and only those are checked again. So is a body that
  imports a file nothing else does (`Span.loads`): skipped, it would
  leave that file out of the program. The text of such a file, and of what
  it imports, must be as it was, but not of the program's others, unless
  it gives something to files that don't import it (a method of another
  file's type: `gives_others`). The next check starts
  from the one of the two whose files differ less from what they are now
  (`Plan.nearer`): the second while mistakes are mended one by one, the
  first once what brought them is taken back. A mistake that is in no body
  (a constant of the wrong type, a method attached to nothing, one of
  syntax, a name declared again: `Program.set_aside`) is put down to its
  file (`Checker.blamed_files`), and all of that file is checked again; an `extern` that a C header declares otherwise, to
  the bodies that name it (`Checker.blamed`). Only a file that can't be
  loaded leaves nothing. A program that
  uses C only in a file that a computed import names (`import("snd.nox"
  if desktop else "web.nox")`) has to be loaded and checked twice, as
  `builtin.target.libc` may already have been read when that file is met;
  the next check takes it to use C from the start (`Plan.libc`), and
  starts over without if that turns out wrong. A type a type
  function makes is named without the last arguments that are their
  defaults (`Result(E)`), and a `with` block's method's `Self` is the type
  it is declared for, so that what is made is the same whichever body
  makes it first. The edit rebuild of the 350,000-line program checks
  one module of 102 (0.42 s instead of 0.72); the compiler's, 1 of 73.
  `nox check` of the compiler after an edit takes 80 ms instead of 560.
- **In any folder.** Paths in what is kept are relative to the current
  folder, so a program built in another one (a second checkout, a
  worktree) takes over what was lowered there: the folder is no part of
  a lowered module's key (`reuse.open`). Of the check, each folder keeps
  its own record; one without any starts from the last record that a
  program of the same name, target and options wrote anywhere
  (`Plan.last` is the file that names it), as if its files had been
  edited since. Units of machine code name their files in full in the
  debug information, so each folder has its own (`Store.unit_name`):
  the first build there lays them out again. The compiler in a second
  folder takes 0.8 s, half of what it takes from nothing.
- **A file of a program, as a program.** `nox check net.nox`, `nox test
  net.nox` and a file opened in the editor check a program whose first file
  another one imports, and `nox test tests/net.nox` one that shares files
  with it. One without a record starts from that of the largest program
  that has the file, or else one of those it imports: a record leaves, for
  each folder that its program's own files are in, a note with its name
  and those files (`Plan.note_folders`, `Plan.relative`). Another file of
  the compiler takes 0.1 s that way instead of 0.5. Reading a large record
  takes longer than checking a few small files, so a program must have
  some text of its own for that (`has_as_much`).
- **Names followed across files.** `reach.nox` gives each declaration of
  the program's own modules a hash of its text and of that of all it
  names, in whichever file, and those name in turn; the bodies that only
  a call reads aren't followed. A module's key is made of those of its
  declarations, so one that names nothing an edit changed is taken as it
  was, whatever it imports: in a program of 169 modules, a procedure
  given another parameter has 4 checked again, its own and those that
  call it, where every module that imports its module, or one that does,
  was.

  The names are told by the text alone, each file's by itself. A word is
  taken for the file's declaration of that name, whether or not a local
  hides it, and `x.name`, where `x` is an import, for that module's; that
  `x` is that import counts by itself (`ALIAS`), as two that change places
  leave the same named of the same modules.
  With `using m;`, a word that this file doesn't declare is `m`'s of that
  name, if it has one (`SHOWN`; which names it shows is a node of its own,
  `NAMES`). Where a text can't say which declaration is meant, all it may
  be are taken: a module used as a value for all that it exports; a
  computed import for each of those it may give. Comments and texts name
  nothing.

  Which type `x` has in `x.name` the text doesn't say, but the check and
  the lowering do. Of the program's own structs, unions and type functions,
  the compiler notes each attached name that it looked for on one
  (`Decls.look_attached`), found or not, and `T.decls` as all of them,
  beside its questions about fields (below). So a method given another
  parameter has its callers made again, not those of others of that name.
  What an instance of a generic procedure looked for is asked for those
  that use the instance (`by_declaration` in `looks.nox`). What the value
  of a declaration was made with, or an instance that too many use, counts
  for who names the type.

  In the text, `x.name` counts for what is attached as `name` to anything
  else (`Graph.strays`): a type of the library's, a builtin one, any type
  (`with T: type { T.name := ... }`). The library's generic code calls such
  methods too, on what it is given: one whose name stands after a dot there
  (`words_of`), or that the compiler looks for (`from`, `to`), counts for
  every module, and so does what is attached to something whose type the
  text doesn't tell.

  C headers, and files read with `builtin.read_file` while compiling, are
  nodes too (`FILES`): after an edit of one, what names something of it is
  made again, not the program. The check's record says which module used
  which (`inputs.Use`).
  That a name is attached twice to one type is an error said of either
  file, so what an attached declaration says includes which files have
  another of its name (`Graph.alike`).

  What each text names is kept in the record by the text's hash, so that
  only an edited file is read again, and so is what the names led to
  (`Reach.told`). After an edit that changes nothing another file could
  see of the edited one (`surface`; most change a body), what its text
  names is looked up there and nothing is followed (`again`). Else all
  of it is followed again: 5 ms for a program of 49,000 lines.
- **Fields followed by name.** A struct declared at a module's top level
  (a plain one, with a field that surely takes room: a number, a `bool`,
  an optional or a slice, or by way of other declarations another such
  struct or one of the library's, `Graph.roomy`) is followed field by
  field: who names the
  struct depends on its `frame` (its text without its fields, and what it
  is `using`), not on them. So a field added to a type that a whole
  program passes around has nothing compiled again for its name.

  What the compiler learns of a struct's fields is noted by it, in the
  type table (`types.Looks`): whoever looks for a field by its name (and
  finds one or none), or asks for its offset, for the type's size, for
  all the fields (reflection, `==`, a literal, taking a value apart)
  says so with `Types.look`, `look_named` or `look_field`, for the
  procedure being checked or lowered (`Looks.asker`). *Anything new that
  depends on a struct's fields must do the same.* A look at an optional,
  a union, an array... is one at every struct it holds by value
  (`Types.is_open`: whether there is any).

  These questions are kept with what was made of them, and with this
  build's answers as one number (`looks.nox`): with each declaration in
  the record of the check (an instance's questions are its users',
  `by_declaration`), with each kept procedure, with each unit. The next
  build takes them only if it answers the same; it needn't ask if no
  field of any struct says something else (`Reach.fields`), nor about what
  is attached to types if none of that does (`Reach.methods`). If one does,
  most answers are still the last build's: the record has each by the type
  it is about, with the program's types that type depends on, those in a
  value of it and those that what made one of them looked into
  (`looks.Rests`, `Answers.rest_on`), and only those that depend on an edited
  one are asked again (`reach.changed_types`, `Plan.settle_rests`; all are
  after an edit of the library). For a field more in a struct that hundreds
  of procedures use, a rebuild of the compiler spent 0.1 of its 0.5 s asking
  them all. What is kept in place of being asked again, the data of
  a literal, say, notes what it was made of itself (`reuse.made_of`). The record's
  are answered last (`Plan.save`): by then the copies that checked the
  program (below) have told their answers with what they lowered. What a
  declaration was made of, a constant's value, a type function's
  instance, is anyone's, so the structs looked at for one
  (`types.NOBODY`) count whole for whoever names them (`Looks.wholes`).
  Should code generation be the first to need such a declaration, after
  the keys were made, nothing it makes then is kept (`Looks.late`),
  unless what was asked for is nothing that any file has (`Looks.absent`).
  The record says both, so that the next build's keys count them from the
  start.

  Questions found to have the answers that something was kept with are
  remembered (`Answers.held`), in the record too, until a field of a struct
  says something else: they needn't be asked in every build. A module
  of which the program uses nothing has no kept procedures; the record says
  so (`Low.nothing`), as nothing of it has to be lowered then
  (`Store.unknown`: how much source nothing is kept of, for which copies of
  the compiler are made).

  The debugger's description of a type (`dwarf.TypeUnit`) says what the
  type is and how it was laid out; of those in kept units, the ones laid
  out otherwise now are described again (`lower.Moved`). Which those are
  is remembered with the other answers, so a change of a struct doesn't
  have every build after it look at all of them.

  And the ones laid out as they were are there for the modules that are
  made again. What an edited module has a variable or a pointer for leads
  to hundreds of types in as many files, of which the build may have read
  none: so a struct or union at the top level of a file whose fields
  nothing asked for yet is only named at first (`Native.debug_type_later`),
  and once the kept units are known, taken from one of these with all that
  it names there (`Native.find_types`, `dwarf.Kept`). What none of them
  describes is described then.
- **What code is made with besides the program.** The files of the
  library, the C headers and what a build looked for count for all its
  kept machine code. A build that reads one more, as an edit imports
  another C header, changes nothing for what is kept: `surroundings.nox`
  keeps them as a list that each build adds to, and only one that finds
  something of it changed starts another. The program's own C headers and
  the files it reads aren't in it, but with the declarations that name
  them (above).

  An instance of a library's generic procedure is laid out with the
  instances of the program's module that it was made for: the one whose
  types or closures it is given (`lower.Native.made_for`). So an edit of a
  closure given to `std.sort` writes that module's units, not one with the
  instances of the whole program.
- **An edited file parsed and linted in part.** The record has, for each
  file the lint said nothing of, a note of each procedure at its top
  level (`lint_kept.nox`): its text's hash, the names it reads, whether
  it uses C, where its body is. After an edit, the file is parsed with
  the bodies of those whose text is still there left for later, as an
  unchanged file's all are (`parser.parse_edited`), and the lint reads
  the others only. What it says of the whole file follows from the notes
  too: whether a declaration or an import is used is asked of the names
  the procedures read. A procedure is read again when what the lint says
  of it may depend on the edit: the file's types or a name it reads that
  the file's top level now has, or has no longer, changed
  (`Kept.fits`). The program's first file is parsed once
  (`Program.parses`); only if that fails are its declarations tried one
  by one (`repair.nox`).
- **Globals' data kept.** The bytes of a global declared at a module's
  top level are kept in `checked/` with what the check found, and the
  next build of the program takes them when a procedure it reuses names
  the global: its type and value aren't looked at (`kept_data.nox`).
  They are what they were if the module's procedures are kept under the
  same key, and if what the values needed after the check (a file a
  global of the library reads, a procedure it runs) is as it was. The
  key doesn't say how large a struct of the program is: a global that
  holds one is only taken if no field of any changed
  (`kept_data.Global.open`). The addresses in it are kept by what they
  are of (`kept_data.Address`): a text, the items of a slice, another
  global by its module and name, a procedure as the units name each
  other's. So the file that declares a table of procedures isn't parsed
  either, and an entry of the table that nothing reads holds its
  procedure back again (`entries.Told`: by what the struct is, since
  no type is looked up for it). Not kept: one in a section of its own, or
  with the address of memory that a run while compiling made. The C such a build compiles declares a global or a type of the
  program only if it names it (`cgen_prog.Gen.make_global`).
- **Checking apart.** A check with at least 256 KiB of source in the
  modules whose bodies it can't skip (a first one, or after a change to
  what many modules see) checks those bodies in copies of the compiler,
  one per core up to 8 (`checks_apart.nox`, `copies.nox`; on Windows in
  twins of it, below), while its own process checks the declarations.
  Copies check their modules whole: if only parts of them have to be, and
  these are less than a third of their text, there are none. What
  each module declares and names (`pieces.read_text`), which every process
  needs for its keys, is worked out just before, on all cores
  (`reuse.read_texts`), so that the copies have it. No thread of the
  compiler runs when it makes them (the lints' and the parser's are waited
  for): as long as one does, each page the compiler writes to for the first
  time after a `fork` has to be told to every core. After an edit there is
  one copy less, as the compiler itself, which takes what an earlier build
  kept, has as much to do as they have. The copies take
  the modules one by one, `main`'s and then the largest first, from a pipe with their
  numbers that all of them read. When none is left, each says through a
  pipe of its own what a build's record says of the modules it checked
  (`Plan.write_found`): which had nothing said of their bodies, and what
  those read, imported and showed the lints across the program. The
  build takes that as it takes an earlier build's record
  (`Plan.take_found`), so it skips those bodies too, and checks the
  others itself: an error or a warning is found and shown where a check
  without copies would. (So it does an instance that a copy said
  something of: `made.said_apart`.) A copy whose answer can't be used (it
  said more than its bodies and instances can account for)
  says nothing, and its modules are checked in the build's process; so are
  those of one that met a file only a body imports, and that file. After
  a check whose lints warned there are no copies, as the lints then read
  every body. `nox check` of the compiler with an empty cache takes
  0.49 s instead of 0.78 s.
- **Twins.** Windows has no `fork`. There the compiler starts processes
  with its own command line instead (`twins.nox`), which load the program
  themselves and are from then on what copies are elsewhere. They are
  started while the program is still being loaded, once its files are 256
  KiB of source that no earlier build knows (`Program.much`), so that they
  are there when it is; or, after an edit, as soon as the bodies to check
  again are that much (`Plan.decide`). Then they are told, through a pipe,
  of a file `checked/files-…` that says where the bodies of all files are,
  and leave those out while they parse (as an edit rebuild does); each body
  is parsed by the twin that checks it. Once the compiler knows what there
  is to check, it writes that to `checked/decided-…`, which spares each
  twin finding it out too, and says so with a hash of the files it loaded
  (`twins.Word`). Twins that go on to lower need to know what each file
  names, too, which takes reading all their texts: the compiler does that
  while they check, and writes it to `checked/notes-…`
  (`checks_apart.tell_notes`).
  A twin that loaded other texts (a file was saved in between) ends, and
  so does one that is told nothing, as after a syntax error: what it would
  have checked is checked in the compiler's own process. Pipes and the
  memory they share are inherited handles, and a twin inherits no others;
  their numbers are in its environment (`NOX_TWIN`). `NOX_APART=nt` makes
  n twins on Linux too, which the tests compare with copies. There is one
  for each core but one, as each does the loading again. A first build
  of the compiler takes 1.65 s on Linux with twins, 1.54 s with copies and
  2.55 s with neither (4 cores).
- **Lints across the program.** `purple.nox` follows the calls of a
  procedure taking a `Stream`, into other modules and the library;
  `orders.nox` compares the atomic operations of every body. When they
  said nothing, the record keeps what they found, by module
  (`unchanged.LintNotes`): the procedures `purple.nox` followed (by place
  and by name), none of which blocks the thread or waits, and the pairs
  of `orders.nox`. The next build takes a module it doesn't check as it
  was then (`Plan.known_quiet`, `Plan.pairs_in`). Of the modules it does
  check, it asks again about each procedure followed then, by its name
  (`Lint.still_quiet`), and compares their pairs with the noted ones. A
  type function needs no such look: its text is in what its module shows, so
  its callers are checked again. The instances of a generic procedure are
  noted by where that is, and those checked again (below) asked again. If a
  procedure blocks now, or a pair has its mirror, the bodies skipped are
  checked after all and both lints read everything, so the warnings are
  those of a whole check. Without notes (the lints said something) every body
  is checked. If a file of the library has another text, the library's
  procedures noted are all followed again (`Lint.library_quiet`): one that is
  as it was may call one that isn't. The pairs of a generic procedure's
  instances are kept even when its module is checked again: the body that made
  the instance may not be.
- **An edit of the library.** The first time a file of the library is seen,
  the record has only the hash of its text (`pieces.read_text`, `new`), as
  most of its files never change. The texts themselves go into the cache once
  for all programs (`Plan.add_library`), and when a file's first edit comes,
  what it showed before is read from there (`reuse.says_the_same`,
  `pieces.earlier_interface`). So an edit counts as one of the program's own
  files does: a body only if the build ran it while compiling, or it tells
  its callers something. What was lowered of the file's other procedures is
  found under the name that its file in `lowered/` had with the earlier text
  (`Store.library_was`). A build after an edit of a body in `std/str.nox` or
  `std/thread.nox` checks nothing of the compiler and takes nearly all its
  units whole: 0.12 to 0.19 s. A mistake in a file of the library is told by
  a run of the compiler without the records of earlier builds, which find
  mistakes in files the program doesn't need too; it leaves them as they are
  (`restart.aside`), for when the mistake is gone. The start-up code
  (`std/start/`) isn't among the files a check's record depends on, and of the
  builtin module, which a check loads late, only its own files are.
- **The body of a generic procedure.** Calling one depends on its parameters
  and its result, like any call; its body is checked for each instance. So
  the bodies that call it aren't checked again after an edit of it, and the
  record has a list of the instances (`made.nox`): what each is, and where
  its generic procedure is declared. Those whose procedure has another body,
  or that asked of types what has another answer now, are made and checked
  again by themselves (`diagnose.made_again`). If one of them has a mistake
  or a warning, who uses it must be told, though the bodies that do weren't
  checked: the record also has where each instance is used, by which body
  or other instance (`made.Use`, 0.2 MB of the compiler's 8 MB), and
  `used_at.nox` goes on from there where this check knows no more. Of the
  instances with one message at one place, that is told which the program
  uses first, as in a check of everything. One that nothing uses any more
  after the edit isn't checked again (`Users.unused`). Only where the record
  doesn't know the way, or a guard that a body begins with fails now, which
  is an error of each call, all is checked (`Options.every`). A body with
  guards (`require`), which every call asks,
  counts for the callers as before, and so does one the build ran while
  compiling. An edit
  of `List.append`, of which the compiler has 574 instances, takes 0.16 s to
  check (0.56 s when all its callers were checked again) and 0.6 s to
  build (1.7 s); a mistake in it is told in 0.14 s (3.5 s when all was
  checked for that). A mistake that changes what the body tells its callers
  about memory (`after_call.nox`) has those checked again too: 0.7 s.
- **Notes left as they are.** What the check and the lowering keep of a
  large program is megabytes, nearly all of it the same after an edit, and
  to make and write it again took a third of a check's time. So if only
  bodies of one file changed since the notes this build began with, 16 KB
  of source at most, they stay (`Plan.does_as_well`, `Store.keeps`) and the
  next build begins with them as well: what it checks and lowers again is
  what changed since then, not since the last build. It writes its own once
  that is more, or another file or a declaration changed. What it lowers or
  lays out again of the other files is kept all the same
  (`Store.has_others`): those a changed procedure was inlined in.
  That is so only if a build with the same options kept its procedures with
  those notes (`Plan.built_so`): a check's say nothing of any, so the first
  build after `nox check` or in the editor's folder keeps all it makes.
- **From one branch to another and back.** What the program was on a branch
  comes back with it, so the record of the check isn't one for a program
  but up to four (`State`, `STATES`), each with the hashes of the program's
  files as they were. A check begins with the one most like what they are
  now (`Plan.nearest`, by a few of the files that differ between two), and
  the record it writes takes that one's place after an edit. If two files or
  more are others, or if one is and an eighth of the program is checked
  again for it, the record goes beside it (`Plan.settle`). With no place
  left, that of a state not used for two weeks is taken, or of the two most
  alike the older's (`Plan.free_slot`): several steps on one branch don't
  drive out another. Units of machine code are kept in the same way: which
  of them a state uses is in its list (`units_ahead.keep`), and a build
  doesn't write over one that another state's list has
  (`Store.unit_name`), so those that are the same are there once. The
  compiler going back to a commit 70 files away: `nox check` 0.03 s instead
  of 0.7, `-O debug` 0.1 instead of 0.9, `-O safe` 0.15 instead of 0.9. Not
  for a program of less than 64 KB of source, where making all of it again
  takes no longer.
- **C procedures declared by hand.** One must agree with every header the
  program's own files import (`Checker.check_externs`), wherever that is.
  The record keeps those the bodies used (`Plan.externs`); when a file
  checked again imports a header, they are compared with it too
  (`Plan.externs_clash`), and if one disagrees every body is checked, to
  say what a whole check says.
- **x86-64.** `x64.nox` saves the registers it gives values in the
  prologue and computes in the others (`rax`, `rcx`, `rdx`...). A compare, or an
  overflow check, that ends its block's work sets the flags the branch
  jumps on; `and`, `or` and `!` in a condition are jumps (`Lower.jump_if`);
  a jump to an empty block goes straight to where that one jumps; copies
  of up to 64 bytes are moves; a multiply by a power of two is a shift. Calls
  follow System V: the scalar parts of an aggregate (`ir.Agg`) decide
  whether it goes in registers or in memory (`x64.classify`, which
  follows gcc for packed structs and vectors). `f80` is computed on the
  x87; `f128`, 128-bit division, `%` of floats and the conversions the
  processor lacks call `lib/std/start/compiler_rt_64.nox`, Nox procedures
  a native build loads and compiles the first time one is needed
  (`Lower.helper`), where the C compiler calls libgcc's and the C
  library's: they give the same bits (NaNs included), and native code
  needs neither library. A failed check that says which values failed
  calls `lib/std/start/runtime.nox` (`fail_index`, `fail_slice`,
  `fail_vec_len`: the prelude's messages, word for word), which panics
  through std's `nox_std_panic`, or `panic_without_std` in a program
  without std (`Lower.fail_with`, `Lower.panic`); a `switch` on strings
  compares with its `equal`, and a copy between parts that may overlap
  calls its `move_bytes`, not `memmove`. The error return trace is runtime.nox's too (the C file's
  `main` and test runner reach it through macros, `Gen.trace_macros`),
  and `builtin.call_stack` follows the frame pointers (the `frame`
  instruction) where the C file has libgcc's unwinder, with
  `builtin.proc_name`, from a table of the program's procedures that the
  object holds (`write_proc_map`: their starts, sizes and names). A
  `linksection` procedure gets its own section of the object
  (`elf.Code`). Linux system calls are library code,
  `std.os.linux.syscall`: inline assembly for each CPU (the prelude
  keeps `nox_syscall` for its own calls, without the C library). Inline
  assembly of Nox's own (`builtin.assemble` in a procedure) is the IR's
  `assembly` instruction (`Lower.assembly`: the inputs evaluated in
  order, the outputs stored in a temporary of the result's type).
  `x64.nox`'s `Gen.assembly` gives each `%[name]` operand a register no
  other operand has (those calls change first, then those they keep),
  saves the registers calls keep that the text takes or changes in a
  slot of the frame, loads the inputs (one whose value is kept in such a
  register from that slot), assembles the text with `asm.nox` into the
  procedure's code, keeping its relocations to other symbols, then stores
  the outputs and restores the saved registers. Text `asm.nox` doesn't
  take, with data, or that takes the address of its own labels sends the
  procedure to C (`Gen.inline_assembly`: GCC's extended `asm`, inputs
  evaluated in order into temporaries, then copied into local register
  variables).
  `builtin.sqrt` is the IR's `fsqrt`, `sqrtsd` or `sqrtss`; in C the
  prelude's `nox_sqrt` and `nox_sqrtf`, the instruction in inline
  assembly on each CPU that has one (C's `sqrt` would set `errno` through
  the C library), and the checker folds it with `ctfloat`'s exact
  `Float.sqrt`.
  `builtin.floor`, `ceil`, `trunc` and `round_even` are `fround`, whose
  `imm` says which way (`ir.ROUND_*`), or the vector kind of the same name
  (there `imm2`): `vroundss` and `vroundps` and, for 64 bytes,
  `vrndscaleps`, AArch64's `frintm`, `frintp`, `frintz` and `frintn`,
  WebAssembly's `f32.floor` and so on.
  `builtin.fma` is `fma`, or the vector kind of the same name, and its
  third operand is what is added: on x86-64 the one of `vfmadd132`, `213`
  and `231` that writes over the operand whose register the result has
  (`Gen.fused`), on AArch64 `fmadd` and `fmla`; in C `__builtin_fma`, item
  by item for a `Vec`, which GCC and Clang put on vectors.
  `builtin.has_fma` and `has_rounding` are known when a procedure is
  lowered, and a branch on them is only a jump (`Lower.jump_if`), so the
  way not taken is never looked at.
- **Optimized builds.** `-O safe`, `-O fast` and `-O small` keep every
  procedure's intermediate form until the last
  is lowered (`Native.make_later`), then optimize them together, each
  after those it calls (`opt_program.nox`), so that what is inlined is
  what is left of the callee; those that call each other in a circle never take
  one of the circle in. It comes after those it only names, too, and
  those it finds in constants (`leads_to`): a call through a pointer may
  turn out to be one of them (`Body.knows`). More are in a circle that
  way (`Body.wide`), and then it takes none of those in. What nothing calls any more isn't in the program
  (`Program.drop_unused`). A thread takes a procedure whose callees are
  all done, of those the one the most work still waits for
  (`Program.ready`), so that a long chain of calls is begun early and
  others go on beside it; what comes out is the same whichever thread
  does what. An optimized form takes dozens of times the memory of its
  machine code, so few stay (`Program.goes`): if no call can take a
  procedure in, its machine code is made at once, by the same thread
  (`make_at_once`); if a single call names it, only the bytes the cache
  gets of its form are left, which that call reads (`Keep.opened`); the
  others, small, stay in just the room they take (`Graph.pack`). The
  350,000-line program needs 0.5 GB with `-O safe`, and needed 2.2 GB
  when all stayed. For one procedure
  (`opt.simplify`), its locals become values (each made once, `ir.Phi`
  where paths meet), and the passes over the values, the blocks and the
  loops go round while that may find more, at most four times. (What is
  known of a value is known before the blocks that use it are looked at,
  so once is enough but in a loop, or once a branch is gone and what it
  asked for isn't needed: what `opt.pass` returns. For a loop `Values.know_more` asks whether what
  comes back to its start changed what is known there: rarely, and a pass
  that finds nothing takes as long as one that does.)
  Small constants are known by their bytes (`Native.find_known`,
  `ir.Known`), so `NONE := ir.NONE`, a field of a constant struct or an
  item of a constant array is a number like one written there, or the
  address of something else, which may be a constant too. (Not the text of
  a place in the source, `lower.says_place`: with it, what the optimizer
  made of a procedure would be made again whenever a line is added above
  it.) A call through
  a pointer that is known to be a procedure's address becomes a call of
  that procedure (`Values.aim`): from a table of procedures, or because
  the procedure that was given the pointer has been taken in. That call
  may be replaced by a body in turn (`Program.one`). (In WebAssembly a
  pointer cast to another type may not be called: `link_wasm.nox` has the
  program stop there, as a call through the pointer does.) A branch
  tells the blocks behind it what its condition was, as bounds of the
  values compared: that is what removes the checks of `-O safe`. (What is
  known of a value is known where it is: in a loop, not of what it was
  the last time around, `Values.into_phi`.) For a variable of a loop, the
  branches on the way to the end of a turn tell which limits every turn
  leaves it within (`opt_limits.nox`): in `while n - i >= 8 { ... i += 8; }`
  `i` is never above `n`, so neither `i + 8` nor `bytes[i..i + 8]` needs a
  check, nor `bytes[i..]` behind the loop.
  Where several ways come together at a branch that some of them know the
  outcome of (`Values.follow`), those go past it, over as many such
  branches as they know (`opt_blocks.thread`): a name of two letters that
  isn't `if` isn't asked whether it is `else`, which takes four.
  A copy, a fill or a comparison of memory of a size known here, up to
  32 to 128 bytes, is loads, stores and compares of up to 16 bytes each
  (`opt_bytes.nox`), not a call of `memmove`, `memset` or `memcmp`: so
  `name.eq("return"&)` compares a length, a number of 4 bytes and one of
  2, and `std.mem.from_bytes` is a load. The code generator has names for
  those procedures in `ir.Module.bytes`, and the bytes of strings in
  `ir.Module.known`. A procedure that is given such a size is taken in
  where it is a small constant even if it is otherwise a little too large
  for that (`opt_inline.sizes_of`).
  Last, `opt_unread.nox` goes through what is still kept in memory from
  the end back: a write that nothing reads before the next one goes, and
  a copy of a struct becomes one of the part that is read.
  A call of a procedure to itself that is the last thing it does becomes
  another turn of a loop (`opt_turns.nox`); in a build without checks also
  one whose result is added to something or multiplied with it, if it
  makes no other. A small procedure that still calls itself takes itself
  in, a few times over (`inline_itself`).
  One that writes nothing but its own locals, reads nothing else that can
  change and calls only others like it gives the same for the same
  arguments (`opt_same.nox`, `ir.SAME`), so a second such call isn't
  made. For `fib(n - 1) + fib(n - 2)` that matters once `fib(n - 1)` is
  taken in, as it asks for `fib(n - 2)` as well: such a procedure takes
  itself in one level at a time for as long as that saves a call.
  What a loop reads from the same place each turn is read once before it
  and stays in a register (`opt_early.nox`): a field that nothing in the
  loop writes, one that each turn changes (`this.at += 1`, which still
  stores it), and an item the turn before wrote (`to[i - 1]` where it
  writes `to[i]`). Each block leaves what it knows to be in memory
  (`Values.held`); at the head of a loop, the address is worked out as it
  is on each way there, and a load is made before the loop if the way
  around it has the value. `to[i - 1]` and `to[i]` are known as different
  memory for that, as one is that far from the other whatever `i` is
  (`Values.item`). The same goes for a call as above that only some of
  the ways to a block have made.
  The checks that are left in a loop of `-O safe` often ask about a number
  that changes by the same each turn (`x[i - 1]`, `m[row * width + k]`),
  or whether a sum of small numbers got too large. If none of them can
  fail in the first turn and in the last, none does in between, so that is
  asked before the loop, and a copy of it without those checks does the
  work (`opt_checks.nox`). Otherwise the loop as it was does: it stops at
  the turn, the place and the message it always did, with what came before
  done. It is placed behind the rest like a panic (`ir.Block.rare`).
  A division by a constant stays one until then, as what is left of it
  is known to be less than that constant: `DIGITS[n % 10]` needs no check.
  Only for the last shape of the procedure it becomes a product
  (`Graph.late`, `Values.divided`), and before that `opt_divide.nox` looks
  for what is only asked of it: `n % 15 == 0` is a product and a
  comparison, without what is left. How often something goes in is asked
  of the number itself (`n / 1000 == 7`, `Values.simpler_compare`).
  A loop over arrays gets another in front of it that does several turns
  at once on vectors of 16 bytes (`opt_vector.nox`; what it does with
  them has a name in the intermediate form, `ir.VecOp`, and each
  processor's instructions for it), as many as are sure to come before
  any of its ways out, a failed bounds check too; the loop as it was does
  the rest, if there is any. In a procedure for a newer processor (see
  "Levels" below) it does two such vectors of the smallest items a turn
  (`Vectors.times`), and what is left goes through a loop with one.
  Before that, what the ways of an `if` store in one place is stored once
  after them (`opt_after.nox`): a way that stores nothing there stores what
  was there, if no other thread can see it, as in a `Vec` or a local array.
  So such a loop may choose between values
  (`and`, `or` and `else if` become one mask). It may add up what it reads or
  look for the largest, and have items of several sizes: it does as many
  turns at once as its smallest items fit in a vector. What it works out
  of them takes as few bytes as the largest number it can be needs, or
  the smallest and the largest if they have signs (`Vectors.span`):
  the difference of two `u8`s fits an `i16`. A loop may go from the last
  item to the first (`Vectors.turns_back`). Over structs, it works on
  their numbers as they lie if all are treated alike (`p.at += p.speed *
  dt`), and otherwise sorts those of several structs by field and puts
  what it writes back in their order (`Vectors.part` and `between`; `ld2`
  to `ld4` on AArch64). That nothing is written where
  another array is read is made sure of before it starts
  (`Vectors.build`), unless they are different variables; the memory a
  procedure's result goes to is its own until the procedure gives its
  address away. A loop that always does the same few turns becomes those
  turns, one after the other (`opt_unroll.nox`), a shorter one if it may
  be left before, as few of them are done then. The inner loops go
  first, as the ones around them may be on vectors then (`opt.loops`).
  What a loop asks each turn and is always answered the same (`if add {
  sum += x } else { sum -= x }`) is asked before it, and there is a loop
  for either answer (`opt_unswitch.nox`): each may go on vectors. Where
  the answer changes once (`i >= step`, as `i` only goes up), the loop is
  done until then, and a copy that doesn't ask does the rest.
  A loop with others in it goes on vectors as well (`opt_outer.nox`),
  where they can't: `for k: in 0..n { sum += a[i][k] * b[k][j]; }` has
  to add up floats in their order, but what the next turns of the loop
  around it (`j`) read lies side by side, and each has a sum of its own.
  All of them have to go the same way, so whatever the inner loops ask to
  go on is the same number in each; what else they ask becomes a choice
  between what either way gives, if both can be done. That what is
  written is read nowhere else, and that no bounds check fails in any
  turn, is asked before the loop, which is there as it was for the rest.
  It comes before the loops in it are tried, as it does more at once.
  Once the loops are what they stay, what does the same to numbers side by
  side is one instruction on a vector too (`opt_lanes.nox`): from the
  stores of up to four of them back (or from where they are put together,
  as two `f32`s are to be passed in one register), as far as each is made
  as the next one. Two operands trade places, a sum becomes a difference
  of the number with its sign turned, and what lies in another order is
  put in this one, where that makes them alike; the rest is put together
  from the numbers, and all of it is only done where it takes fewer
  instructions than before (`Lanes.worth`).
  A branch that only chooses a value (`if x > most { most = x }`) becomes
  that choice (`opt_choose.nox`, `ir.Op.select`), as a processor that
  guesses wrong which way it goes loses fifteen turns or more: where up to
  four cheap instructions are done on either way, nothing that could fail
  or be seen. Not where a load, or arithmetic on floats, waits for the
  answer the next time around (a search that goes on where it is told to),
  which a right guess doesn't; nor where the largest number so far is kept
  with where it was, as few are larger than all before them.
  Six tests or more that ask one after another whether a number is this or
  that one (`if k == 0 { ... } else if k == 1 { ... }`, or an `if` for
  each variant of a union) become a jump table, as a `switch` has, if the
  numbers lie close enough together (`opt_chains.nox`).
  Two branches that ask whether a number lies between two others
  (`c >= '0' and c <= '9'`) are one comparison, of the number less the
  lower one, without a sign; that happens before the loops are looked at,
  so a loop that counts such numbers can be on vectors. What is chosen
  between is made simple (`Values.of_three`): `n + 1` or `n` is a sum with
  whether something is so, and the processors have instructions for that
  (`Shape.carries` in `opt_x64.nox`, `Shape.picks` in `opt_a64.nox`). A
  mask of what was chosen looks through the choice where both have the
  same bits there (`Values.under`), so the steps of a checksum don't wait
  for each other.
  A `Vec` of 16 bytes is one value from the start (`Lower.by_vectors`),
  and a local that holds one stays in a vector register, though its
  numbers are read, or written one by one (`opt_slots.nox`, `Wide`).
  A slot also says which 16 bytes of it are a `Vec` by its type
  (`ir.Slot.vectors`): where a struct of them is only copied and passed,
  before the calls are replaced by what they do, nothing else tells that
  its bytes are to move as vectors (`Split.typed_vectors`).
  Its operators, comparisons and conversions are instructions on all of it
  where the processor has them (`Lower.vec_binary`, `vec_compare`,
  `vec_whole`); what it hasn't is written item by item, as a loop if there
  are eight or more, which may be put on vectors like any other
  (`Lower.lanes`). Before AVX2 numbers of 8 bytes are compared by their halves
  (`Lower.vec_eights`). A mask has a byte for each item, so `any` and `all` read
  it as a few numbers of 8 bytes. On x86-64 `opt_masks.nox` finds those
  questions and asks the vectors that the mask was made of: one instruction
  gives the highest bit of each byte (`ir.Op.signs`). `count` and `first`
  are written as such questions right away (`Lower.of_mask`, instead of what
  the library says), and `Values.wide_signs` asks them of the numbers as
  wide as they were compared. `select` makes the bytes as wide as the
  numbers it chooses from (`Lower.vec_select`), which is what was there
  before they were bytes (`Values.mask_again`); the smaller of two numbers
  is one instruction (`Values.least`). `pack` moves a block at a time, each
  to where the one before ended (`Lower.of_pack`): by an instruction for it
  with AVX-512, elsewhere by one that puts bytes or numbers in the order that
  a table has for each mask of eight. Several conditions of the same
  numbers, such as those of UTF-8, are first put together one vector at a
  time and only then asked (`Asked.of_same_items`), so that wider vectors
  stay whole, and take fewer instructions where the constants of two of them
  can be one (`Values.simpler_vector`).
  A product of `i32`s stays one `ir.VecOp.mul` until `opt_terms.nox`, which
  knows what numbers were widened from 16 bits (`Terms.range`) and writes
  each sum of their products with constants, or with each other, from its
  terms, if that takes fewer instructions than as it is written
  (`Terms.weigh`). Products of bytes and of `i64`s are put together there
  too, from those of 16 and of 32 bits. In safe builds a product also says
  what is lost of it: all of each is made, and one check asks whether
  anything is above the low half of one of them
  (`Lower.vec_checked_product`).
  A `Vec` that is put together from numbers of others, by `shuffle` or one
  by one, is found in the finished procedure by where each of its bytes
  comes from (`opt_weave.nox`): the same is done for stores side by side of
  numbers from vectors or from memory, however the program says it. The
  fewest instructions that bring the bytes there are looked for: two
  vectors' numbers in turn, one's in another order, any bytes from AVX2 on
  and on AArch64. What is made for one vector costs nothing for the next, so
  a block of 8 by 8 numbers that two loops turn around takes 24 of them.
  A vector of memory that `shuffle` takes is loaded whole first, so that
  this knows that all of it may be; where nothing puts its numbers together
  in fewer instructions, each is loaded by itself again (`one_by_one`).
  For that a loop that only moves the numbers of `Vec`s is written out
  before anything else is tried (`Unroll.moves_only`), also if it is long.
  Three or more small numbers of a local that lie in 4 or 8 bytes, like a
  colour's, are one number where the local is copied far more often than
  one of them is read or written (`Split.together`).
  Where nothing but addresses asks for the counter of a loop, those that
  the processor hasn't got in its loads and stores (an array of structs,
  the rows of a table) are variables of the loop instead, which go up by a
  constant (`opt_steps.nox`).
  The registers are then given out by what each saves
  (`opt_regs.nox`): a value that lives across a call gets a register
  calls keep, or is saved around it if the call rarely runs. One that is
  left without takes the register of others, if it saves more there than
  all of them do (`Regs.make_room`), and they look for another. What is
  still in the frame then may be in a register for a loop or for some
  instructions of a block: in a free one (`Regs.split_loops` and
  `split_block`), or in that of something which is only needed later and
  goes to the frame meanwhile (`Regs.lend` and `lend_block`). A comparison
  that only the branch or the choices right after it ask for stays in the
  flags and takes none (`Regs.in_flags`). A procedure
  that calls nothing and needs no place in memory has no frame, and a
  last call is a jump (`Gen.tails`), so neither shows its caller in
  `builtin.call_stack`; C at `-O3` does the same.
  Where only some of its ways need a frame, it is made there
  (`opt_late.nox`): a procedure that looks at something and mostly
  returns, `if list.len == 0 { return; }`, saves and restores nothing for
  that. The blocks before are placed and written as a procedure of their
  own, in registers that needn't be saved, and what goes on moves to its
  places when the frame is made (`Gen.late_enter`). A call that never
  returns, such as a failed check, only gets the two instructions that
  make it part of the call stack, at the end of the code. (Not on Windows,
  whose unwinding tables start with the frame, and not with `-O small`:
  the code gets longer.)
  In a frame, what is named most often lies nearest to `rbp`
  (`lay_out_frame`), where an address takes one byte. A value of 8 or 32
  bits keeps what is above it in its register unless something asks for
  that to be 0 (`find_loose`), and one that only the next instruction uses
  stays in `rax` for it (`find_passed`).
  `-O small` is the same with other choices: only what is shorter than its
  call is inlined, loops aren't repeated or aligned, blocks that end alike
  share that end (`opt_tails.nox`), a division stays one unless its
  product is shorter, arguments are pushed, and a procedure has one place
  where it returns. Of its machine code, too, what ends alike shares that
  end before the jumps are made short (`share.nox`): where blocks
  meet, the constants and registers moved are often the same. A program
  linked here has no symbols then, its procedures follow each other
  without a gap (`Unit.lay_out`), and so do its segments in the file:
  each starts on a page of its own in memory only (`Linker.layout`), also
  what the dynamic linker makes read-only (`Linker.segment`).
  On Windows calls keep `rsi`, `rdi` and `xmm6` to `xmm15` as well
  (`x64_opt.nox`, `machine_win`), which a procedure that uses them saves
  at the top of its frame, pushed or stored, as its unwinding table says
  (`Gen.unwind_info`). What goes by the address of a copy there is that
  address to the optimizer (`opt_win.nox`): a parameter is a pointer the
  procedure's own slot is filled from at the start, so that one split into
  its parts loads only those it uses, and one still whole in the end is
  used where it came (`in_place`).
  A constant that a loop uses and that takes an instruction of its own is
  made before the loop, as long as registers are left (`opt_hold.nox`).
  For AArch64 all of this is the same. `opt_a64.nox` gives the intermediate form its
  last shape and `a64_opt.nox` makes the instructions, with what that
  processor has: an operand shifted, turned or extended in the
  instruction that uses it, a product added or subtracted in one,
  `csel` and its kin, a bit tested and branched on. Loads and stores next to each other become `ldp` and
  `stp` as they are written (`Enc.paired`). Floats and vectors no
  instruction holds lie behind the procedure's code (`Enc.literal`; on
  x86-64 too, where that is all but 0: `Asm.literal`). On Linux a frame of
  up to 504 bytes has the frame record at its bottom, so that one `stp`
  makes the frame and one `ldp` ends it (`Gen.under`); the call frame
  rules of the object say so for each procedure (`elf.Frame.rules`).
  What making a procedure's machine code takes in memory the next one on
  that thread uses again (`make_some`), so the compiler builds itself in
  1.5 GB.
- **Levels.** A procedure for a newer processor (`levels.nox`) is a second
  copy, lowered from the same checked body, whose `ir.Func.level` says what
  its code may use; one of a higher level is never put into one of a lower.
  Lowering and the optimizer work on vectors of 16 bytes as in all others,
  because AVX2 does nearly everything in each half of its registers as SSE2
  does in all of one; a loop does two or four of its vectors a turn. Only in
  the end `opt_halves.nox` makes one value of 32 bytes (`ir.Ty.v256`) of two
  that are made alike: it starts from loads and stores side by side, goes on
  to what these read and what reads them, through loops too, and keeps what
  saves more instructions than it takes to put halves together and take them
  apart. For AVX-512 it then does the same with two of 32 bytes, for one of
  64 (`ir.Ty.v512`). What isn't the same in each half has steps of its own:
  numbers made larger, or two vectors made one of smaller numbers. Numbers
  that go from one half to the other in a `shuffle` are one instruction on the
  whole register from the start (`Lower.turned`), whose order is a constant
  made larger from bytes (`constants`). On 64
  bytes a compare gives a mask, a bit for each number, made a vector again
  at once: what follows knows only those. The instructions of such a
  procedure are all written as AVX has them (`Asm.vex`): one written as SSE2
  has it makes some processors wait after one of 32 bytes. For the same
  reason a procedure that used those clears their upper halves before it
  returns or calls (`vzeroupper`, `Gen.upper`). A debug build has the
  copies and none of the rest. On Windows calls keep `xmm6` to `xmm15`, but
  nothing above their 16 bytes, so a longer vector that lives on over a call
  is in memory meanwhile (`Regs.loses`), as one of 16 bytes on AArch64. In C
  a level's procedure has a `target` attribute, except for Windows
  (`levels.in_c`).
- **Optimized builds after an edit.** An optimized program is made of
  units, and a build takes those an edit leaves as they were whole, as a
  debug build does (below). What becomes of an optimized procedure also
  depends on those it calls, and on who calls it. So the graph kept with
  a unit says of each of its procedures (`whole.Opt`) how often it was
  called (once, or more), whether the program still needed it after its
  calls were replaced, which procedures it called or named as it was
  lowered and what it could tell of them (`Keep.tell`: the size, whether it only
  gives a value, and its body if that may take the place of a call), and
  what it names now; and of each constant they name what that says, with
  all that is found from it (`Keep.constant_tell`; one from which more
  than 32 others are found isn't followed). Once every procedure that must be is lowered, those
  and the ones in the units are one graph, in which only the first are
  optimized: where one calls a procedure of a unit, what became of that
  is read from the cache (`Round.stub`). Then each unit is asked whether
  all this still holds (`opt_units.nox`). One where it doesn't is given
  up: its procedures are lowered after all, and the rest is asked again,
  until none is given up. A line added above a procedure moves the places
  its checks name (`"src/main.nox:3:7"`), also in the units of those that
  took it in. So what is told of it has them by the declaration they are
  in and how many lines below its first line (`places.nox`), and a unit is
  taken with the numbers written again in its texts (`Places.fit`), unless
  one has more digits or fewer now. After an edit of one of its procedures the
  compiler takes 197 of its 202 units whole and optimizes 14 of its
  20,334 procedures, and that build takes 0.16 s instead of 3.7 s.
  A build that comes to a procedure in a unit it doesn't take still finds
  most of what it needs. The cache's `optimized/` has an entry for each unit
  (`opt_keep.nox`): for each procedure its optimized form, if a call may
  be replaced by it, and its machine code with its relocations, unless
  every call was. It is found by a hash (`Keep.find`) of its form before
  it was optimized, as it is kept (below), and of what it could tell of
  those it calls. Both name symbols and the places of failed checks by
  numbers, which move with every edit, so in what is hashed and what is
  kept they are numbered in the order the procedure first names them
  (`forms.Refs`), with what the machine code depends on beside them:
  whether a symbol is reached directly, a function or data, and what a
  small constant holds. Both kinds of files keep a form as the same bytes
  (`forms.write`), so a procedure taken from `lowered/` brings the hash of
  its form with it (`ir.Func.kept`), and how often it calls each other
  one: its form is read only if the optimizer has to make it again
  (`reuse.read_kept`).
  What finds an earlier build's work finds this build's as well: a third of
  a program's procedures are the same as another but for the names in them
  (`List(A).append` and `List(B).append`, where `A` and `B` are pointers),
  and have the same key. So the first is optimized and becomes machine
  code, and the others take that with their own names (`Program.alike`,
  `Keep.share`). Each still is a procedure of its own in the program.
  The optimizer compares the places of failed checks, and literals, so in
  an optimized program the same place and the same literal is there once
  (`Native.place_once`, `Native.literal_once`), in whatever order the
  procedures that name them were lowered. The program is the same, byte
  for byte, as one built without a cache (`tests/run.nox`,
  `Case.edited_again` and `Case.taken_again`). `NOX_REUSE_REPORT=1` says
  how many procedures were as they were, how many units were taken whole,
  and why the others weren't.
- **Seeing what it does.** `NOX_NATIVE_REPORT=1` prints how many
  procedures became machine code and why any others didn't;
  `NOX_DUMP_IR=1` prints the intermediate form of each one that did,
  `NOX_DUMP_OPT=1` what the optimizer made of it. `NOX_OPT=1` optimizes
  debug builds too (the suite can run so), `NOX_OPT=0` none, and
  `NOX_OPT_MOST=N` only the first N procedures: halving N finds the one
  that is optimized wrong.
  `NOX_PROVE=1` checks that each optimized procedure finds what it reads
  in the register or the place in the frame it reads it from, on every way
  through it (`opt_proof.nox`), and ends the build if one doesn't;
  `NOX_PROVE=f_name` also prints that procedure, with where its values
  are. The suite does so with the compiler's own procedures and a random
  program's (`Case.proof_check`).
  `bin/nox run tests/run.nox -- --backend native` runs the suite with it (by
  default the suite builds through C, the backend every target has), and
  `NOX_NATIVE_REPORT=1` also prints the time spent lowering and making
  machine code. `NOX_TIME=1` prints how long each step of a build takes
  (loading and checking, the procedures, the object file, the C
  compiler, the link) and the memory in use after it (`phases.nox`).
- **Stack sizes.** What a call needs follows from the whole program, but
  what each procedure adds to it is kept with its machine code
  (`stack_tells.nox`): its frame (`x64.compile` returns the return address,
  the saved `rbp`, the frame and the most it passes on the stack to a
  call), the kind of its own type (a hash of it), and what it *tells*
  (`ir.Func.tells`): the kinds of pointers it calls through that the
  optimizer left (`ir.Call.kind`), those it converts to others or gives to
  C, the C functions it takes the address of, and whether it asks or takes
  a `Format`. The calls are its relocations; one that isn't a call's says
  whose address is taken where. All of it is in the unit's object
  (`link.Object.stacks`), so `nox stack` takes what didn't change from the
  cache like a build (`driver.stacks_of`, `stack_tells.whole`). The start of
  a program without an OS is still C, measured from `-fstack-usage`
  (`driver.frames_in_c`, kept in the cache by the C's text). A program with
  more in C is made with `Native.keep_frame` noting each procedure's
  frame and calls, and its C measured beside it.
- **The table of `builtin.stack_need`.** A program that asks (any that uses
  std's evented streams) is made once, and made again as fast as another.
  The table
  is an object of its own (`units.Stacks`), counted
  by `stack.needs` as `nox stack` counts, on a thread that starts once the
  others are laid out: only the linker waits for it. A procedure whose address global
  data has as a pointer of another type counts for both. A program with C,
  or without units, is made a second time with `nox stack`'s information
  instead (`driver.fill_stack_needs`).
- **Debug information.** In a debug build each statement's line is
  an instruction of the intermediate form (`ir.Op.line`, the line the C
  backend's `#line` names), and the procedure's own line and the `}` it
  falls off at are rows too; the assembler keeps a row per line where
  the code changes line (`Asm.line`). `dwarf.nox` writes them with each
  procedure, its parameters and locals (`ir.Func.vars`: their slots,
  located from the frame base, the caller's stack pointer) and their
  types. A type is the C backend's, described as the C defines it
  (`Native.debug_type`, `Native.debug_compound`), so that gdb and
  lib/gdb/nox-gdb.py show the values of a program with no C file as
  they show the C's: a struct's fields at their offsets, a packed
  struct's fields that don't fill whole bytes as bit fields, a tagged
  union as its tag (an enumeration of the variants' names) and a union
  of the payloads, an optional as its value and `has`, an array as a
  struct of one C array, `str` the `nox_str` typedef. A struct or union
  with a name is described once in a program of units (below), in a type
  unit of its own (`dwarf.type_unit`): each compilation unit only names
  its signature, a hash of its name, which `units.describe_types` numbers
  apart from the types a unit describes itself (pointers, arrays, tags).
  A unit's object carries the type units of all it names
  (`link.Object.types`), kept with it, and `units.objects` writes the
  first of each signature to an object after the units'. An f-string's
  procedure has no line (`ir.Func.stops`): every f-string that writes
  the same shares it. The `.eh_frame` rules were there from stage 1.
- **Without the C library (Linux on x86-64 and AArch64).** The check decides, once
  the files are loaded (`diagnose.uses_c`): a program whose own files
  import no C header and declare no C function or variable (`extern
  name: T`, no value), built without C files, `-l` libraries or the
  sanitizers (`driver.links_libc`), is built with `builtin.target.libc`
  false (NOX_LIBC=1 keeps the C library, and `nox c` writes C for one).
  The compiler is such a program itself (what it needs of C elsewhere is
  in files it doesn't load there: `compiler/nowhere.nox`), so its release
  runs on any Linux of its processor. (The first compiler, built from a seed by the
  C compiler, has the C library; `bin/nox`, which that one builds, hasn't.)
  Its C starts with `#define NOX_NO_LIBC 1` (`cgen_prog.nox`): the
  prelude then defines `memcpy` and its kin and `strlen` (weak symbols:
  gcc calls them; on x86-64 and AArch64 a short copy is two moves that
  may overlap and a longer one 32 bytes at a time, as `rep movsb` takes
  as long to start as to copy a kilobyte), a few `printf`-like helpers,
  and takes its memory with `mmap`. The driver adds `lib/std/start/linux.nox` (`_start`,
  the signal return, `clone`'s and the fiber switch's few instructions,
  in assembly; `_start` and a new thread's first frame mark the
  outermost frame for unwinders) and links with `-nostdlib -static
  --eh-frame-hdr -lgcc -lgcc_eh`. A C build that uses
  `builtin.call_stack` also gets `#define NOX_CALL_STACK 1`: libgcc's
  unwinder walks the stack, and the prelude gives it what it asks the C
  library for (`_dl_find_object` of glibc 2.35 on and the older
  `dl_iterate_phdr`, both from the program's own ELF header,
  `__ehdr_start`; `malloc`, `free`, `abort`). On macOS a C build finds
  where a procedure starts by its symbol, so `-O small` keeps the symbols
  of a program that uses `builtin.call_stack`.
  `lib/std/os/linux_process.nox` keeps the process's state: the
  arguments, environment and auxiliary vector from the stack `_start`
  is given, the thread-local data (the program's `PT_TLS` segment copied
  below the thread pointer, x86-64's variant II; on AArch64 above it,
  after two words, variant I), `exit` and its
  handlers, and each thread's crash handler on its own signal stack
  (stack overflows and bad addresses become panics). Threads are
  `clone` with futexes: one mapping each (a guard page, the stack, the
  signal stack, the thread-local data, then the thread's record), a
  detached thread unmapping itself after `set_tid_address(0)`; `Mutex`
  is Drepper's three-state futex lock and `Condition` a sequence number.
  Fibers switch registers themselves (`nox_linux_switch`). There,
  `std.libc`'s names are compile errors that say so (`missing`).
- **Linking it itself.** A `build`, `run` or `test` of such a program
  (an executable or a test runner, no `--lib`, no C or assembly files,
  `nox stack` too) leaves nothing in C: the machine code has `main`
  (`Lower.main_body`, calling `runtime.nox`'s `start_args`, the test
  runner's `test_start`...), its data and the stack table
  `builtin.stack_need` reads (`stack_tells.table`). The
  driver (`driver.start_up`, `driver.own_link`) assembles the program's
  global assembly with `asm.nox` (std's start-up code, and in a debug
  build the `.debug_gdb_scripts` section that names nox-gdb.py,
  `cgen_prog.gdb_script_assembly`), links it with the object by
  `link.nox` (entry `_start`) and makes the file executable
  (`fchmodat`): no C compiler or linker runs. The linker gets the
  object as `link.read` would read its file, made from the same layout
  (`elf.object`, `lower.Object.linkable`): no object file is written
  and read back unless the C compiler needs one. The code's
  relocations go to the linker's form once, from the `Code`s, and the
  debug sections are the `dwarf.Piece`s' bytes, not copies. The linker
  lays out the whole file (sections, symbols, section headers) before
  writing a byte of it, then copies and relocates each input straight
  into its place in the file (`Linker.relocate`): in pieces of about
  8,192 relocations or 1 MiB, shared out between threads (`split`,
  `fill_some`; a section whose relocations aren't in order of
  their places is one piece). The linker looks up a name once for each
  object that has it, and numbers it (`Names`); which relocations ask
  for something but a place (a GOT entry, the dynamic linker, a symbol
  nothing defines) is found once, for the objects on every core
  (`Linker.look`), with the threads that relocate later (`crew`). Only
  the gaps between sections and
  inputs are zeroed: each byte of the file is written once. The
  program's code and its relocations grow with `memory.allocator`
  (`Native.place`), whose big blocks the kernel moves rather than
  copying them (`mremap`; `memory.advise` marks the heap's whole block
  for huge pages, as a mapping split in two can't be moved). A procedure that stayed C
  (`LinkError.missing`), or assembly `asm.nox` doesn't know, sends the
  build to the C compiler as before; with no C compiler, the error names
  the procedures. `NOX_LINK=cc` always links with the C compiler.

- **Parsed only when read.** The same record keeps, for each of those
  modules and each file of the library, where the bodies of its
  procedures are (`A.Region`: the braces, and the lines between them).
  The next build parses a file lazily when its text is the same and,
  for the program's own, when its check and lint said nothing
  (`Plan.lazily`): the lexer
  doesn't read the lines between the braces, the parser keeps each
  body as its braces with what it needs to parse it later
  (`A.Later`), and a pass that reads a body (`ProcLit.body`: checking
  it, running it while compiling, making an instance, a lint) parses it
  then, under a lock, into memory of its own. A pass that only needs to
  know whether a body says something (`undefined`, for a parameter a
  call frees) looks at its text first, once (`ProcLit.may_undefine`). The lazy
  parse is checked against the whole one: if a body the record noted is
  read another way after all (the region of another procedure, or read
  as a block), the file is parsed again without the record's regions.
  A lowered procedure's f-strings are kept by what they write
  (`reuse.format_who`), so replaying it doesn't need its body.
- **Declarations parsed only when read.** Of such a file not even the top
  level is read again. The parse that the record comes from notes each of
  its statements in 32 bytes (`parser.Stated`): where it is, the name it
  declares and on what, and what a pass asks of every declaration, whether
  it is an import or may import something, is a global of a thread or a
  section, has a value. `parser.parse_again` makes the tree of those
  notes: a plain declaration has its names and place, and its type and
  value are parsed when something asks for them (`Decl.type_expr`,
  `Decl.value`, under the file's lock; the bodies in it are left for later
  in turn). Statements that aren't plain declarations, imports, `using`,
  `export`, `with`, runs, are parsed at once, as the passes that load the
  program read them. *A pass over all declarations should ask what the
  notes tell* (`has_value`, `may_import`, `may_be_placed`; `value_read`
  gives a value only if it is parsed), not for each value: a compositor
  of 49,000 lines and the C headers it imports have 32,000 declarations,
  of which an edit rebuild parses 1,500. The translation of a C header
  (below) is kept with its notes, and the names it declares are looked up
  by the thread that reads it (`modules.header_scope`).

- **A few files for hundreds of entries.** The procedures of each module
  and the machine code of each unit are entries of their own, 650 for the
  compiler, but not files: Windows takes milliseconds for each file that
  is made, written and renamed, more with a virus scanner looking on.
  Each process of a build writes one file with all of its entries, a pack
  (`lowered/NUMBER.pack`, packs.nox), and then adds a record for each to
  `lowered/index-COMPILER`, in one write at its end: the hash of the
  entry's name, the pack, where it is there, how long it is, and a hash of
  these four. The last record of a name counts. Nothing locks and nothing
  is written twice: an entry's name and what is in it say all that it was
  made from, so any that is there whole is right, and a build that misses
  a record another is just writing, or finds a pack cut short or gone, only
  makes something again. Each entry begins at a multiple of 8 bytes: the
  long lists in a unit (its relocations, which types its debug
  information names) are there as they are in memory, and on Linux and
  macOS, where packs are mapped, a build uses them where they lie
  (`reuse.read_items`). A pack goes when later builds have kept each of its
  entries anew (`finish`, at the end of a build) or when none was used
  for five days, and the daily look for old entries writes an index without
  the records that count no more (`clear`).
- **Little else per file.** The record also keeps what each module
  showed (`reuse.interfaces`) with the hash of its text and of which of
  its procedures were read: the same again is taken as it was
  (`Memo.kept`), not worked out from the text. A module's text is
  hashed once, as it is loaded (`Module.hash`). The files of the
  cache's `lowered/` are mapped, not read (packs.nox; `cache.file_bytes`
  for others, shared libraries too; read on Windows, where a mapped file
  can't be replaced or deleted), and a replayed
  procedure's symbols, places and debug types are mapped in flat tables
  (`reuse.Numbers`). Whether a build is up to date looks at the sizes of
  its files before hashing any (`uptodate.same_sizes`), and reads those
  changed since that build first. The record names the files the program
  loads: they are handed out to the threads before the first is parsed
  (`Program.hand_out_known`, the longest first), not as each import is
  met, and read once, for the record's comparison too
  (`Program.handed_out`).

- **Read while the check runs.** What a build uses after its check is
  mostly what the last build of the program used: a list of it is kept
  beside the program's record (`units_ahead.keep`). When the check
  starts, the threads that parsed the files read the units on that list
  (`Units.start`: their graphs and objects), and when one is
  needed only whether what its procedures see is as it was is left to
  ask (`whole.open`). The files that wait to be asked for (`Program.fill`)
  are on the list too, also after a `nox check` alone (`units_ahead.add`):
  the threads parse those before the program's first file is loaded
  (`units_ahead.read`, `Program.these_come`), and so they do the files
  that a warning is told of, which never wait (`Program.whole`). Whether the headers the program imports changed (each
  is made of others, which the cache's entry names by size and time) those
  threads look at first, all at once (`Cache.headers_ahead`). A unit or a header no thread has begun is read
  where it is needed (`modules.Job`). The C headers of the record are
  translated and parsed there too, from the text the cache keeps
  (`Program.hand_out_header`); `import_header` takes one if this build's
  text is the same. What a header shows is the hash of that text, so
  that a unit which depends on one doesn't have it translated
  (`Program.header_hash`). A header's translation into Nox is kept too
  (`modules.translate_header`, in `c-headers/` under the hash of the
  preprocessed text, the target and the compiler): only its Nox text is
  parsed in the next build. The headers that no build kept, those of a
  first one, are preprocessed all at once when the program is loaded
  (`Program.headers_beside`: each C compiler has a thread that waits for
  it and translates what it made), and what came of them is loaded before
  copies are made (`Program.end_beside`). The error of a header that isn't there, or
  that says `#error`, is kept like a text (`Cache.keep_failure`), with what
  it depends on: a build with one it can't look at again reuses nothing
  (`inputs.unsure`). The threads end before the process is copied,
  or once the units are laid out.

- **The library known to every program.** The first build of a program
  has no record. What a record says of the library's files doesn't
  depend on the program, so it is also kept by itself, in one file of
  `checked/` for all programs (`unchanged.Library`: where the bodies
  are, what each file shows): a program built for the first time parses
  those files lazily, all of them at once.
- **The library known to no program.** The first build of all, or one
  without a cache, has no such file either. Where the bodies of a library
  file are, its lines tell then (`outline.nox`): the library is written as
  `nox fmt` writes it, so a body ends at the first `}` as far to the left
  as the line its procedure begins on. Half of the library's text is
  bodies, and hello world needs a hundred of them. The rest of the
  file must parse, or it is read whole. A body with a mistake, or that ends
  elsewhere, is found when something needs it (`parser.statements`), and
  what is wrong with its file is said then, as for one read whole
  (`Lazy.broken`, `broken_library` in `nox.nox`); in the editor it is left
  without statements. What a body tells its callers (`after_call.told`)
  isn't asked of a file that no earlier build knew: what the file shows
  the others has all its text (`pieces.read_text`), so the first edit of a
  library file counts for all who see it, and those after as described
  above.
- **The library's files loaded when named.** Without a cache, what a file
  of the library imports is loaded when the name it gives it is first
  looked up (`Program.waits`), as C headers are: hello world needs 25 of
  the 118 files that `std.nox` leads to. The files that attach something
  to a type of another file are loaded with `std.nox`, since a call of
  that names no import (`modules.ATTACHING`; a test finds them all). A
  file may so be loaded while procedures are lowered: its top-level
  statements run before the first of its own is (`Checker.safety_of`).
  Whichever files are loaded, and when, the program is the same.
- **Files told unchanged without reading them.** Nothing has to be read
  of a file to know that it is as an earlier build found it: its size and
  the time it changed last say so (`cache.Seen.known`, `modules.are_same`).
  Programs can set the time a file was written, as `cp -p` and unpacking an
  archive do, so it is another one, which the system notes for every change
  of a file and nobody can set (`texts.Known.changed`: `st_ctime` on Linux
  and macOS, `ChangeTime` on Windows). Two files made at once can have the
  same time, and one take the other's place with the folder it is in, so
  the file's number goes into it. As with Git and Go, a time counts only if
  it was 2 seconds old when the file was read (`inputs.settled`): a later
  change could have the same. Else the file is read and its hash compared.
  That is so for each of the program's own files where the system doesn't
  tell this time (the compiler built with Linux's C library, FreeBSD, WASI,
  Windows before version 1709 of Windows 10), or not to less than a second
  (FAT, file systems made as images); the library's then go by the time they
  were written.
- **The library's files that nothing asks for.** With a record (the
  program's, or in its first build the one for all programs), if all the
  library's files are as they were (`unchanged.all_same`), those that would
  wait (above) become modules
  that aren't read (`Module.waits`), in the order in which loading all of
  them would add them (`Program.place_imports`, from the imports that the
  record has), with what they show, their hashes and where their bodies are
  from the record. `Program.fill` reads one once something needs what it
  declares or its text: a name looked up in it, a type kept with the
  machine code, a generic method. The next record takes over what
  the last one said of those that weren't. If a file read so isn't what its
  time said, the record is deleted and the command run again in the
  process's place (`Program.start_again`). When one of the
  library's files did change, all are read. `NOX_REUSE_REPORT=1` says how
  many weren't. `lib/builtin.nox`, which nearly every program needs, is
  read and parsed on a thread from the start (`Program.read_builtin`).

- **The program's own files parsed when asked for.** A file that has the
  text it had, and that the last check found nothing wrong in, waits like
  the library's (`Program.leave_unread`, `Module.of`): whatever looks at
  its tree, its text or its names has it parsed first (`Module.tree`,
  `source`, `scope`), so nothing else has to know that it waits. After a
  small edit of the compiler that leaves 160 of its 184 files alone. What
  a file gives to code that doesn't name it must be known without it, so
  the record has the names each attaches to types
  (`may_wait.table`), and asking for `T.name` parses the files that attach
  it (`Decls.place_for`). A file waits only if it gives nothing else that
  way (`may_wait.written`): no statement, procedure exported to C or method
  in a `with` block, and all it attaches something to must surely be a
  type, also after the edit (`Decls.end_doubts`). Threads parse
  those that the last check or build asked for meanwhile (`Program.come_ahead`). While a mistake stays in
  another file they wait too: whether it is told hangs on what the program
  names, which the record and the texts tell (`is_used.nox`, `Own.passed`).

  Laying out a type needs the fields of the types in it by value, not of
  those it points to (`Decls.complete`): of these it only counts whether
  they take room, since a pointer to a struct with nothing in it has no
  bits, and the text of one field mostly says so (`Types.is_zero_sized`,
  `decls.takes_room`). A struct asked for that while its own fields are
  worked out was reached through its own pointers, and does. The check of
  a declaration also looks at the types it names, for mistakes in what a
  type function made, but not at those at the top level of a file, whose
  own check tells of them (`Decls.complete_named`).

- **Attached declarations placed when named.** Of a file that comes from
  the cache, `T.name := ..` isn't attached to its type until something
  asks for one named so (`Decls.place_named`; `Decls.waiting` has them by
  name): finding its type reads the declarations its path names, and an
  edit asks for few of a program's thousands. What must know them all has
  them all placed (`place_all`): `T.decls`, a module's list of what is
  attached, and saying what is wrong, so that a name attached twice is
  always found. The parser notes which declarations make a type or are
  another name of something (`parser.Stated`), so that a path can be
  followed without parsing what it names.
- **Bodies of an edited file left unparsed.** What each of its
  declarations says (`reach.nox`) comes from the record where its text is
  the one the record knows (`pieces.Earlier`), and the rest of the file is
  parsed for what is new.
- **Memory made ready ahead.** A rebuild after an edit is mostly one
  thread's work, and the kernel clears each page of memory when it is
  first used, which was a sixth of that thread's time. On Linux another
  thread now has the kernel make the pages ready a few megabytes ahead of
  it (`ahead.nox`), once 4 MB are used. On Windows it touches them itself.
- **A program linked over the one before.** On Linux a program of 1 MB or
  more is linked straight into the file of the one it replaces, if that
  isn't running, has no other name and is on ext4, XFS or in memory
  (`in_place.nox`): its pages and its blocks on the disk are there
  already, and clearing, copying and allocating 30 MB took a third of the
  time linking takes. The file has another name (`NAME.PID`) until all of
  it is written. `nox run` and `nox test`, whose program may be about to be
  started by another, go over the one before that, kept beside it as
  `-program.spare` (`uptodate.spare`): the two change names at once
  (`in_place.changed_places`). On Windows it is a new file in memory: to open the old
  one for reading has the virus protection look through all of it.
- **Only what an edit changed linked again.** The bytes of all but a few
  objects are in that file already, and right where neither they nor what
  they name are elsewhere now. So a debug program of 1 MB or more for
  Linux on x86-64, without a C library, is linked again by `relink.nox`:
  the compiler's own, with 490 objects and 547,000 relocations, in 1 ms
  instead of 14.
  - Room: the code, constants and debug information of each unit have zeros
    after them (`dwarf.with_room`, `Linker.groups_of`), so one that grows a
    little moves nothing. Units stand in groups of about 16, chosen by the
    hashes of their names, with more room after each group, and one that
    outgrows its room moves only the rest of its group. It is 2 % of the
    program.
  - A record of each link is kept in the cache (`links/`): the file, by its
    number, size and times, and of each object a hash of what it is
    (`id_of`, kept with the unit), where its sections went and the hashes
    of its names. The program's file gets a time to the nanosecond
    (`in_place.stamp`), so one that something else wrote to since isn't
    taken for it.
  - The next link lays the sections out as ever, so it is the program a
    link from nothing makes, then writes what is new or elsewhere, applies
    the relocations of the others that name what moved, and changes the
    unwinder's table, the symbols and the headers. What is unusual (a new
    kind of section, other thread-local data, a weak name) or much (a
    quarter of the program) is linked from nothing.
  - `NOX_LINK_REPORT=1` says which it was and why, `NOX_PROVE_LINK=1` links
    from nothing too and stops if the two differ, and `NOX_LINK_LEAST=1`
    has programs under 1 MB linked this way, for tests.
- **What Windows does besides.** Its virus protection looks at a file just
  written when it is opened, for up to 20 ms, so the edited file is opened
  on a thread as soon as its size shows that it changed
  (`uptodate.read_ahead`). `user32.dll` and `shell32.dll`, which only
  `nox install` and `nox setup` need, are loaded by those: they took
  4 of the 9 ms that starting the compiler takes (`windows.on_demand`).
  A question about a file takes ten times as long as on Linux and a new
  file a millisecond, whatever its size, which is most of what a small
  program's build spends:
  - Threads write what is kept, and the command ends when they have
    (`Cache.write_beside`, `write_until_end`).
  - `packages.prepare` follows the imports of all of the program's files
    before a build looks at its entry. What each imports is in the entry
    (its `imports` lines, `uptodate.imports_of`), so a file whose size and
    time are as they were isn't read.
  - The entry names the files that changed last first: the next edit is
    most likely in one of those, and what follows needn't be looked at.
  - The folder for what the C compiler is given is made once something is
    written there (`driver.folder`).

- **The C compiler asked when something needs it, once a day.** A program
  that uses no C is built without one, so a build starts with the target
  asked for, or this machine, as the table has it, and looks for the C
  compiler only once something asks for its command
  (`target.Compiler.words`): a C header, a C file, the link of most
  targets. (`driver.ask_first` asks before the check where the options
  say so already.) A build is for what the C compiler builds for
  (`target.query`: `cc -dM -E`). Where that isn't what the build began
  with, such as with a 32-bit gcc alone on a 64-bit machine, or one whose
  `char` is unsigned, the command starts again, with `NOX_ASK_CC=1`,
  which has the compiler asked first (`restart.again`). `--cc` does so
  from the start.
  The lines of its answer that matter are kept in the cache's
  `c-compilers/` by the compiler's path, size and time
  (`Cache.macros`), for a day: what it builds for may be set in a file
  of its own. A script's answer isn't kept. An entry of `builds/` names
  the C compiler (a hash of its command, its file, size and time) only if
  that build asked for it. First build ever of hello world: 35 ms instead
  of 44, for WASI 32 instead of 53.
- **One object per module.** A program all in machine code, for each of
  its targets (`ir.Module.whole`), is linked from units
  (`units.nox`, Native.unit_for): each module's procedures, its
  instances' (of its generic procedures, of its type functions'
  methods), the f-strings' (in 16 units, by a hash of what each writes:
  `Native.format_unit`), and the helpers', each an object of its own
  with its own symbols, copies of the strings and constants it uses,
  places of failed checks and compile unit, plus one object of the
  globals' data and the table of procedures (`units.globals`, made from
  the units' objects). A unit's bytes don't depend on the order the build lowered
  procedures in: its procedures are laid out by where they are
  declared; every symbol but a thread-local one is reached directly
  (`ir.Module.near`), not according to whether it was defined yet;
  f-strings' procedures and helpers are named by what they are (what
  they write, a type's description); an object one
  place names (a literal's, a constant's: `DataHow.single`) is copied
  into the unit that names it; and the names `Gen.unique` numbered in
  the order they were asked for are given again in the order of where
  they are declared (`Native.final_names`: module, line, column, and for a
  body's `static` the procedure it is in, as each instance of a generic one
  has its own; a number is skipped when that name is another's own, as
  `open_2` beside two procedures named `open`; a constant by its symbol's
  name, not by the C of its value). `NOX_LOWER_LAST_FIRST=1`
  lowers in another order, to check that; `NOX_UNITS=0` makes one
  object. The units are laid out on every core. A program with the C
  library (`ir.Module.libc`) is made of units too: a C
  function or variable (`ir.Sym.outside`) is reached through the GOT,
  since a shared library may define it (the linker relaxes that when
  it doesn't), each unit is written as an object of its own
  (`elf.file_of`) and given to the C compiler, and the C file beside
  them holds only what `main` and the C of the program's machine code
  need (`Gen.native_file`): its declarations sorted by kind and name,
  types after the types they hold, names as the units give them
  (`Native.renames`); so it is the same whatever was lowered or
  replayed, and an edit rebuild doesn't change it.
- **`--coverage`.** The runs of a statement are counted in the eight bytes
  before the text of its place, `FILE:LINE:0` (`places.RUNS`,
  `Lower.count_run`), so all that copies places, keeps them or writes them
  again when lines move has the counts too, and an edit rebuild with
  `--coverage` is like any other. The bytes are 1 each as the program
  starts: the text has no 0 byte before its end. A unit's places are
  writable data then, with a row that says where they are, and
  `nox_counts` is the table of the rows (`units.count_table`), which
  std/start/runtime.nox reads as the program ends (`write_runs`). In an
  optimized build a block that never runs reads all the places of its
  procedure, so that a statement which the optimizer leaves out has a
  place still (`Lower.keep_counted`). The report (`coverage.nox`) parses
  the program's files for the procedures that weren't compiled as nothing
  calls them: their statements never ran. It leaves out those that only
  code for another system names, or that ran while compiling, which the
  check knows (`Plan.pruned_in`, `check.ran_key`) and the program carries
  as rows without runs (`coverage.rows`). A program that has something
  left to C, or for WebAssembly, counts in C (`Gen.coverage_tables`).
- **`nox test --fuzz`.** A procedure is changed as soon as it is lowered,
  before the optimizer (`fuzzed.Trace`): each of the ways its code goes
  counts itself in a byte of one table, and before integers are compared
  both go to another. Which bytes are a procedure's is a number made of
  what it is, so a procedure kept from an earlier build is right in any
  other; two ways may share a byte, as in AFL. `main` tells
  std/start/fuzz.nox where the tables are, which does for
  `std.testing.fuzz` what prelude.c does in C (`NOX_FUZZ`): empties them
  before a run, says after it whether something new was reached, and keeps
  the input of a run that panics or crashes. The text comparisons of
  `(*[]T).eq` are noted by the library itself (`nox_fuzz_same`). The
  library's own files that the fuzzer runs on tell nothing
  (`fuzzed.is_traced`).
- **Units kept whole.** A build with a cache keeps each unit it laid
  out whose procedures are all kept (`reuse.Store.keep_unit`): its
  object, a graph of its procedures (`whole.written`), and for each name
  in it that several procedures or globals would have, and got with a
  number, whose it is (a hash, `Native.share_names`): the numbers follow
  their places in the files, so with one more or one fewer, or two that
  change places there, others have those names (`Native.unit_fits`). In the graph a
  procedure is a number, with what it is (`reuse.who_of`: its place in
  its module, an instance's arguments, by `identity.nox`), the
  procedures it names (one of the unit by its number, another by its
  unit and what it is) and what else it asked of the build
  (`reuse.scan_step`: globals, C functions, types' `==`), written so
  that another build can ask the same (`reuse.ask`). The units of
  f-strings' procedures have one too (`whole.written_formats`, from the
  symbols their code names), which holds while the modules of the types
  they write show the same (`reuse.format_homes`).
  The next build takes a unit's graph if its modules, and what they see,
  show the same (`whole.open`), and follows it from the procedures it
  meets there (`Native.try_light`, `Native.visit`), from unit to unit,
  marking what is reached and asking each request once. No procedure is
  looked up, named or replayed for that; one gets a `ProcDef` and a name
  only when a procedure lowered in this build names it. A few are still
  replayed by themselves (`whole.Node.alone`, `reuse.replay_light`):
  those that asked something only their body can name, and exported ones.
  Once every procedure is written (`Native.late_units`), a unit is taken
  whole when all of its procedures were reached, none of them made in
  this build, and each of its names is given the same way
  (`Native.unit_fits`); the procedures of the others are written after
  all (`Gen.write_again`: replayed in full, or lowered), which may reach
  more, and the units are looked at again. After an edit, the compiler
  takes 183 of its 184 units whole, 16,298 procedures of which 14 are
  looked at one by one. What asks whether the program reaches a
  procedure must ask of these too (`Native.reaches`: std.testing's hooks,
  `Gen.testing_hook`), not only of those with a name in the build. A
  build that has much to keep (a first one) does it in a copy of the
  compiler (`apart.keep`), while it compiles the C and links; that one
  makes two more, and each keeps the next unit that none of them has.
  Where nothing is copied (Windows), threads write the files beside the
  link (`Cache.write_beside`).
- **Lowering apart.** A native build with a cache whose program's own
  modules have nothing kept yet (at least 256 KiB of their source: a
  first build, a cleared cache) has them lowered in copies of the
  compiler, one per core up to 8 (`apart.nox`; on Windows only in the
  twins that checked them), and builds as an edit rebuild does, replaying what they lowered. They are
  the copies that checked those modules, if there were any (above): one
  that has said what it found goes on with the modules whose bodies it
  has, then with those the others haven't come to
  (`copies.Work`: the numbers of the modules each checked are in a pipe
  that all of them read). It doesn't wait for the build to know the keys
  they are kept under, which depend on what every body read: it lowers
  with those it can tell (`Store.guessing`) and changes them to what the
  build wrote in `lowered/keys-…` before it hands over the first module
  (`Store.take_keys`). After an edit that many modules depend on, though,
  most of what these reach in others and in the library is kept, and so are
  many of the modules' own. So if
  there was a build before, a copy lowers only what can't be kept
  until it knows the keys: its modules' own procedures whose text, what that
  names or what they asked of types changed, as far as it can tell
  (`Store.may_have`). Then it lowers the rest (`Apart.later`, `Apart.off`)
  but for what it finds there (`Native.is_kept`), which the build finds as
  well, without waiting for the module (`Coming.holds`). With a field added to
  `check.Checker` the copies lower 334 procedures so, not 1,102. A copy lowers every
  procedure its modules declare that isn't generic or run while compiling,
  and what those reach (the library's procedures, generics' instances,
  procedures inside others), but the procedures declared in the others'
  modules (`lower.Apart`, `Gen.write_proc`), and what another copy
  claimed before it, in a table that they share (`copies.Claims`). It
  writes no C and doesn't trim the cache.
  A copy that has lowered a module hands over all it lowered since the
  one before (`parts.Teller`): it puts that (`Store.write_new`) in memory
  that it shares with the build's process, which reads it right there
  (`copies.Room`; in files of `lowered/`, if there is no such memory or it
  is full), and says so through a pipe. On Windows, with a file for each
  module, the virus protection looked at each when it was closed and when
  it was opened, 0.4 s of 2.8 for the compiler itself. The build doesn't wait
  for all of them. It starts with `main`, and a procedure of a module
  still to come, or that a copy claimed and hasn't handed over, waits
  (`parts.Coming.holds`) while others are replayed, and so does, until
  the last copy ends, what only the build has come to so far (start-up
  code, what a global's value names); only when nothing
  else is left does the build wait for the next module
  (`Coming.next`). The module with `main` is the first the copies take.
  Units don't depend on the order their procedures are met in. A program
  that isn't made of them does: there the build waits right where it needs
  a procedure, in the order it always has. If a program turns out not to be
  (a procedure is left to C) once some came in another order
  (`Coming.mixed_up`), it is made again in order (`driver.compile_once`),
  which the cache notes for the next build. A procedure no
  copy kept is lowered in the build's process, and the program is the
  same as one built without copies (and as an edit rebuild of it).
  The build's process has the most to do on one core, so on Linux the
  copies take a lower priority once they lower (`copies.give_way`): it
  gets a core whenever it needs one, not less than half of one.
  A copy can't tell which procedures the program reaches, which only
  lowering it all finds, so it lowers some the build won't use: the build
  goes on to compile the C and link while the last copies end, and takes
  the rest before it keeps what isn't theirs (`apart.keep`; each writes
  the files of its own modules). A copy stops at its first
  error and hands over what it lowered before; a build that fails ends
  the copies. `NOX_APART=n` makes n copies whatever the size (0: none).
- **What an edit changed, apart.** An edit can leave every module's key as
  it was, or most of what a module has, and still change hundreds of
  procedures: a field added to a struct that many use moves the others.
  The build looks for them before it starts
  (`apart.changed_in_copies`): the procedures declared in modules whose
  units it can't take whole (`Native.is_changed`) that aren't kept as they
  are now (`Native.is_kept`). If they have 2,500 lines or more, copies of
  the compiler lower them, each the next one of a list, the longest first,
  with the closures and instances those reach. Meanwhile the build takes the
  units it can and replays what is as it was, and a procedure still in a
  copy waits (`Coming.not_yet`). With a field added at the start of
  `ir.Func`, 329 of the compiler's procedures, that is 0.42 s in place of
  0.55. What a build keeps for the next one is written by a copy as well, if it is
  250 procedures or more, while it links (`apart.keep`).
- **Linking with the C library itself.** A native build of a Linux
  program with the C library (an executable, a test runner or a shared
  library, no sanitizers or linker script) links
  it with `link.nox` too (`driver.own_dynamic`). The C compiler
  compiles what the program leaves to C, if anything (kept by its hash
  as before), and says how it would link: `cc FLAGS -### c.o -o nox-program LIBS` prints
  the linker's command (`link_inputs.plan`), whose start-up objects,
  directories, libraries and options the build follows. It understands
  the options GCC and Clang pass on Linux (`-pie`, `-dynamic-linker`,
  `-z now`/`relro`, `--hash-style`, `--build-id`, `--as-needed`,
  `--push-state`, `-Bstatic`, `-s`, `-L`, `-l`, `-rpath`,
  `--fix-cortex-a53-843419`...); any other option, a
  linker that isn't `ld`, an input it can't read or a symbol nothing
  defines sends the build to the C compiler's link as before
  (`NOX_LINK_REPORT=1` says why). `link_inputs.gather` reads the inputs
  in the linker's order: objects, archives (only the members defining a
  symbol still wanted, again until none is added), linker scripts
  (`libc.so` is one: `GROUP`, `AS_NEEDED`, `INPUT`) and shared libraries
  (`link.read_shared`: the exported symbols of `.dynsym` with their
  versions, the `DT_SONAME`); a library given `--as-needed` is needed
  only when it defines a symbol the program uses. `link.link_dynamic`
  then writes a position-independent executable (or one at a fixed
  address with `-no-pie`) loaded by the dynamic linker: `PT_PHDR`,
  `PT_INTERP`, `PT_DYNAMIC`, `PT_GNU_RELRO`; the symbols it imports in
  `.dynsym`, with the GNU hash table (the SysV one with
  `--hash-style=sysv` or `both`) and the version each comes from
  (`.gnu.version_r`: a reference without a version binds to the oldest
  one, as `ld` does, so `pthread_cond_wait` is `GLIBC_2.3.2`'s);
  relocations for the dynamic linker in `.rela.dyn` (`RELATIVE` for an
  address of the program's own, `GLOB_DAT` for a GOT entry of an import,
  `TPOFF64` for an imported thread-local; all bound at start-up, as
  nothing is bound lazily); a 16-byte `.plt` entry per imported procedure a call
  reaches directly; and copy relocations for data of a shared library
  the code reads directly (`environ`, `stdout`), its other names
  (`__environ`) exported at the copy. The program's own symbols that a
  shared library also defines, or reads, are exported too, so both
  find the same one. The build id is a hash of the file's bytes
  (`id_hash`, in four independent lanes). Linking the compiler itself
  this way takes about 50 ms instead of 200 ms, and no object file is
  written for its machine code: its edit rebuild takes 0.55 s instead
  of 0.71 s. `NOX_LINK=cc` links with the C compiler.
- **No C file with the C library.** A program
  linked with the C library (an executable or a test runner; libraries:
  see below) has its `main` in machine code (`driver.starts_itself`, `lower.main_glue`),
  and `lib/std/start/with_c.nox` has the rest of what `prelude.c` would
  bring: the crash handler, its stack for each thread, the guard pages
  of fibers, C's `stdio` written out at the end. `Gen.native_file`
  tells whether something is left to C all the same (`NativeFile.needed`:
  a procedure the code generator can't make, a C header's inline
  function): only then is a C file written and compiled
  (`Built.needs_c`; not for `nox_windows_environ`, where Windows' C
  runtime keeps the environment, which `link_pe.environ_file` finds by
  the import libraries), with `NOX_OWN_START` defined, so that prelude.c
  leaves out what with_c.nox has. Without one the program's global
  assembly is assembled here (`driver.without_c_file`), and the C
  compiler is only asked how it would link, with an empty file in the
  place of the C file's object. `NOX_LINK_REPORT=1` says when a C file
  is compiled. `--keep-c` and the sanitizers still have a C file. The
  first build of a small program takes 94 ms instead of 176 ms this way
  (for Windows 75 ms instead of 147 ms).
- **Linking Windows programs itself.** An x86-64 Windows program in
  machine code (an executable or a test runner), built there or on
  another system with MinGW's gcc, is made of units and linked by nox
  too (`driver.with_mingw`, `link_pe.nox`). As with the C library on
  Linux, the C compiler compiles only what is left to C and says how it
  would link (`cc -###`; the options MinGW's gcc passes, `--subsystem`,
  `--stack`); the answer is kept in the cache's `c-links/` by the
  command, the C compiler's own file and `LIBRARY_PATH`, so an edit
  doesn't start the C compiler at all, and asked for again if the link
  it names is refused. `coff.read` reads the objects and the members of
  archives that define a symbol still wanted: an import library is an
  archive too, whose members hold the pieces of the import tables
  (`.idata$2` to `$7`), so an import needs nothing special but that
  `__imp_NAME` counts as `NAME`. A bare `.dll` or a `.lib` as an input,
  or an option it doesn't know, sends the build to the C compiler's link
  (`NOX_LINK_REPORT=1` says why). `link_pe.program` then follows GNU
  ld's script for PE: sections by the name before the `$`, sorted by
  what follows it; one copy of each COMDAT section; `.CRT$XC*` and
  `.tls$*` between the symbols the start-up code looks for; the lists of
  constructors; the symbols the script defines (`__ImageBase`,
  `___crt_xc_start__`, ...). C code that reads a DLL's variable without
  `dllimport` gets an entry in the list of pseudo relocations that
  MinGW's start-up code applies. The image can be loaded anywhere
  (`.reloc` from every 64-bit address). Built from the same objects,
  the program has the bytes of GNU ld's but for the padding between
  procedures (`int3`, not `nop`) and the time stamp and check sum of
  the header (0). Rebuilding the compiler for Windows after an edit,
  from Linux, takes about 0.19 s instead of 0.76 s.
- **Windows programs without MinGW.** A program for x86-64 Windows all in
  machine code, without C files, `-l` libraries, `--cflag`s (but
  `-mwindows`) and global assembly, needs nothing of MinGW's: its C runtime
  is `ucrtbase.dll`, which is part of Windows 10 and later.
  `own_windows.make` makes one COFF object with what MinGW's start-up files
  and import libraries would give, and `link_pe.program` links it with the
  program's units: where the program starts (`mainCRTStartup`: the x87's
  64-bit precision, the runtime's set-up of the arguments and the
  environment, `main`, `exit`), the import tables, `_tls_used`,
  the probe of large frames (`___chkstk_ms`) and the manifest. It must know
  the DLL of each name
  the program doesn't define: std's `extern` declarations name theirs or
  are among the runtime's in `KNOWN`; others are looked up there, or, on
  Windows, in the DLL's own list of names (`own_windows.given_by`), read
  where Windows lays the DLL out only to look at: loading it as a program
  does runs its start and loads the DLLs it needs, which took 9.6 ms for
  ui's gallery and up to 90 for one DLL the first time. A name that isn't found
  leaves the link to MinGW (`NOX_LINK_REPORT=1` says why), and without
  MinGW an `extern "NAME"`'s library is believed. On GitHub's Windows machine
  the first build ever of hello world takes 72 ms instead of 131, and the
  program has 66 KB instead of 96.
- **What a Windows program takes from the C library, kept.** That is
  some 190 objects out of 20 archives, the same after nearly every edit.
  `link_inputs.gather_kept` writes them to one file of the cache's
  `c-links/`. Its name is a hash of the linker's command and of what the
  program's own objects show (`link_pe.own`: the names they use and none
  of them defines, and those they define that others may use), and it
  lists the files read and the folders searched, each with its size and
  the time it was changed: one that isn't as it was, and the archives are
  read again. A program with C files or objects of its own reads them
  each time. `link_pe.own` finds the definitions of the program's own
  names before the rest is read, so the linker doesn't look them up
  again.
- **Names of the system's in kept machine code.** A procedure for
  Windows can reach two symbols that its intermediate form doesn't name:
  `___chkstk_ms` (a frame of a page or more) and `_tls_index`
  (thread-local data). Kept machine code has numbers of their own for
  them (`reuse.nox`, `TO_CHKSTK` and `TO_TLS_INDEX`; `opt_keep.nox`,
  `Keep.system_number`), or none of these procedures could be kept: for
  the compiler itself 1,850 of 16,700, and their modules' units with
  them. Rebuilding it after an edit, on Windows, takes 0.16 s with
  `-O safe` instead of 0.6 s, and as long in debug mode instead of
  0.22 s.

- **Linking macOS programs itself.** A program for Apple's processors in
  machine code is linked by nox too (`driver.macos_as_asked`,
  `link_macho.nox`), with the objects of its C files
  (`macos_object.read`: what C has, not Objective-C's or C++'s own); one
  with an option that `macos_inputs.plan` doesn't know, a static library
  (`.a`) or an object with debug information (which the program would
  have to name for the debugger), by the C compiler
  (`NOX_LINK_REPORT=1` says why). The C compiler says once how it would
  link (`cc -###`, kept in `c-links/`): the system's version, the SDK's
  folder and the libraries. A Mac has no files of the system's libraries,
  only lists of their names (`.tbd`), which `macos_inputs.find` searches
  for what the program lacks; another library is read itself
  (`libNAME.dylib`, its export trie). The program has what Apple's linker gives
  it: a 12-byte jump in `__stubs` and an address in `__got` for each
  procedure of another library, *chained fixups* (each place that holds
  an address says what it is and how far the next one is, so the system
  corrects a page at a time), the unwinding entries as one table
  (`__unwind_info`), the names other programs may ask for as a tree, the
  symbols (none of its own with `-O small`), and the digests of its
  4 KB pages: macOS runs no program without a signature on these
  processors, and one by nobody (*ad hoc*) is enough. An address of the
  program itself that the code would read from `__got` is computed
  instead (`Linker.apply`). `NOX_LINK=cc` still links with Apple's. On an
  M1 of GitHub's the compiler is built again after an edit in 0.12 s
  instead of 0.27 s (`-O safe` 0.12 s instead of 0.25 s).
- **macOS programs without Apple's tools.** A program for Apple's processors
  all in machine code, without C files, C headers, `-l` libraries,
  `--cflag`s and global assembly, needs no C compiler, on a Mac or
  elsewhere, and none is looked for. std declares what it uses of the C library
  itself (`lib/std/os/darwin.nox`; `tests/lang/macos_headers.nox` compares
  that with Apple's headers), and `own_macos.libraries` says which of the
  system's libraries has each name, instead of the SDK's lists: std's
  `extern` declarations are the C library's, `extern "NAME"` is from the
  library `SYSTEM` has for that name, and a name without a library must be in
  `KNOWN`. For one that isn't, a Mac's own library is asked (`dlsym`). A
  name that isn't found leaves the link to the C compiler, and without
  one an `extern "NAME"`'s library is believed. The program is for macOS
  11 and later (`own_macos.FIRST`, or `MACOSX_DEPLOYMENT_TARGET`), where the
  C compiler's are for the version of the machine that builds them.
  On an M1 of GitHub's the first build of a small program takes 0.04 s
  instead of 0.13 s.

- **Libraries.** `--lib` and `--shared` make a library of the same machine
  code (`driver.starts_itself`; `lib/std/start/library.nox` instead of
  with_c.nox: a library has no `main`, handles no signals and gives its
  threads no stack for crashes, which would be 64 KB of every thread of the
  program that loads it). It is made of units, all in one place
  (`ir.Module.library`, `whole`), so its procedures reach each other
  directly, but it can be loaded anywhere. A program can have
  several libraries, each with its own std: only the `extern` procedures
  of the program are for others (`Built.exports`), not std's own
  (`nox_...`). A static library is one object (`library.joined`): the
  units' sections one after the other, the other names local, and on
  ELF and COFF the names that only relocations use gone; its archive has an
  index, as from `ar rcs`. The objects of C files are further members. A
  shared one is linked by the linker of the system's programs:
  - `link.nox` (`DynOptions.library`): no interpreter and no start, the
    names given to others in `.dynsym`, a name that no library on the
    command line has left to the program that loads this one, `DT_SONAME`
    from `--cflag -Wl,-soname,NAME`. A procedure beside each thread-local
    variable (`nox_tls_NAME`, `elf.ask_procedures`; `ir.Module.tls_asked`)
    asks `__tls_get_addr` where the thread's is, and so does the code of C
    files (`Linker.ask_words`). Reading its distance from the thread
    pointer would be faster, but a thread that already runs has room for
    some 2 KB of such variables, all libraries' together (with musl, none).
  - `own_windows.nox` with `link_pe.nox` (`Options.library`): `.edata`, and an entry point
    that sets up the C runtime's list for `atexit` and runs it when the DLL
    is unloaded. A DLL with C files is linked by MinGW's gcc, with
    `-static-libgcc`; GNU ld 2.42 lists the places of thread-local variables
    among those that Windows corrects when it loads the file elsewhere, which
    `link_pe.mend` takes back.
  - `link_macho.nox` (`Options.library`): `MH_DYLIB`, the file's name as
    `-o` has it in `LC_ID_DYLIB`, as Apple's `cc` does.

  Building a small library again after an edit takes 12 ms on Linux instead
  of 80, and 18 ms on an M1 instead of 148.

- **Kernels.** A program for `x86_64-freestanding` or
  `aarch64-freestanding` is lowered as a Linux program without the C
  library is, but that a thread's variables are plain ones
  (`Module.one_thread`), and that its start is its own: `nox_start`
  (cgen_prog.nox) is C, with the memcpy, memset and panic hooks of
  prelude.c that the program may replace, and so is its
  `builtin.assemble` text. The C compiler compiles that file, which the
  cache keeps while it is the same. The linker script is GNU ld's (or
  lld's) to read, but it is run directly (`driver.linked_directly`), with
  the command that the C compiler says it would run (`cc -###`,
  `link_inputs.linker`; kept in the cache): Clang has gcc link for it,
  gcc its `collect2`, and that the linker, 40 ms for the 6 that a small
  kernel's link takes. When the linker fails, the C compiler links after
  all, or says what is wrong; `NOX_LINK=cc` has it do so from the start. `driver.ALREADY_SO` are the
  `--cflag`s that ask nothing of the machine code; any other `-m…`, `-f…`
  or `-O…` leaves a kernel to C, a debug build too, since such a flag may
  say what its processor can't do. tests/bare/ runs such programs under
  Linux.

- **WebAssembly.** A program for `wasm32-freestanding` or `wasm32-wasi`
  is all machine code or all C (`driver.wasm_target`, `own_wasm`): one
  with assembly, or with what `lower.nox` leaves to C, is made by Clang as
  a whole (`NOX_LINK_REPORT=1` says why). The lowering is the one of the other
  targets, with addresses of 4 bytes (`Module.ptr_size`, 4 also
  for what `usize` and a slice are made of); `Module.wasm` says where it
  differs. What the C file would have for std is
  `lib/std/start/wasm.nox`.

  Under WASI, `lib/std/start/wasi.nox` has the export `_start`, which
  calls the same `main` as a Linux program's start, and std calls the
  host itself: `lib/std/os/wasi.nox` has what `std/libc.nox` names, by
  the calls of `wasi_snapshot_preview1` (a path is opened from one of the
  directories the host gave, chosen as wasi-libc chooses it; the current
  directory is a variable). `builtin.target.libc` is false then. Whether
  the program needs the C library isn't asked of its text, as on Linux:
  Clang would make all of it, so it counts what the program reaches, and
  that shows when it is linked (`no definition of puts`). It is then
  compiled again from the start, by Clang with wasi-libc and
  `builtin.target.libc` true.

  WebAssembly has no registers and no jumps to an address: its
  instructions take their operands from a stack and leave their results
  there, a procedure has any number of *locals*, and a jump leaves a
  `block` or goes back to the start of a `loop` that it is in.
  `wasm.compile` leaves a value on the stack where it is read once and
  nothing in between could change it (`Gen.push`), and gives the others
  locals, which they share when no two of them are needed at a time
  (`Gen.place`). It puts the blocks of the intermediate form inside each
  other by which of them dominates which (`Gen.structure`; Norman Ramsey,
  *Beyond Relooper*, 2022), each in a `block` that ends where others jump
  to; `wasm_shape.shape` then makes `if`s and `else`s of most of them,
  going by where the code's blocks and jumps are (`Gen.marks`), and
  leaves a value that every way out of one sets last on the stack.
  128-bit integers, `f80` and `f128` are two
  `i64` each; what they are computed with is
  `lib/std/start/compiler_rt_64.nox`, as on AArch64. The value of a
  call that is read once, right after it, stays on the stack too, and a
  load moves past stores to other places (`Gen.passes`). A procedure
  with a frame has one end that gives it back, which every return leaves
  its blocks for (`Gen.whole`).

  Nox's own procedures take and give numbers: an aggregate of at most
  four is those (`opt_wasm.pieces`; a slice is two parameters, or two
  results), any other its address. A `struct.packed` is whole integers
  (`Lower.bits_as_ints`). An integer after the second of a result
  travels as an `i64` (`opt_wasm.back`): V8 writes four bytes of an
  `i32` there and in some cases reads eight, and the wrong upper half
  then ends in an address. That was seen in V8 12.4, in about one run of
  three of a large module; `tests/wasm/values.mjs` looks for such types.
  A `bool`, `u8` or `u16` has zeros above it in its `i32`, in
  parameters, results and locals (`wasm.nox`, `Above`), so it needs no
  mask where it is read; one that JavaScript gives gets its mask at the
  start.

  Exports and imports are passed as Clang passes them instead (an
  aggregate with a single number in it as that number, a vector as its
  items, any other by its address), so they mean the same through both:
  `lower.nox` makes those procedures and calls of numbers itself
  (`Lower.for_host`). A pointer to one is called as every pointer is, so
  where the two ways differ for its types the C compiler makes the
  program (`Lower.host_taken`).

  The optimizer works on addresses of 4 bytes there (`Func.ptr_size`,
  `Func.word`), and leaves out what WebAssembly hasn't got: vectors, and
  the steps that fit code to registers. Its own part is `opt_wasm.nox`: the
  numbers of an aggregate are loaded before a call and stored after it,
  and any other aggregate is an address, so the passes see through calls
  as they do on the other targets. `opt_steps.nox` makes more addresses
  variables of their loop, as no load or store has an index; but the
  loop ends by one of them only if that is read or written in every
  turn, as any other could come around all 2^32 addresses to its end
  early. A load or store adds its offset without wrapping, so one to
  more than `NEAR` is only part of it where the address is known to be
  of something (`Gen.reaches`).

  Memory has the stack first (1 MB, growing down: a program that needs
  more reaches below 0, a trap), then the data. A procedure's variables
  whose address is taken are in its frame there; `__stack_pointer`, a
  global of the module, says where the frames end.

  The code names a procedure, a type or a place in the table by its
  number in the module, which only the linker knows: the objects
  (`units.nox`, `elf.nox`; kept between builds as those of the other
  targets are) leave room for the longest, five bytes, and have a
  relocation there (`link.R_WASM_CALL`, ...). `link_wasm.program` writes
  each as short as it is, except in a module with debug information,
  whose addresses count the bytes of the code. It also leaves out the
  procedures nothing leads to from an export, and the imports only those
  ask for (`Linker.drop_unused`): the optimizer has put many of them
  where they were called. Procedures with the same code are one, as those
  of a generic for several types of pointers (`Linker.find_same`): they
  start out as the same if their bytes are, and are told apart by what
  their relocations lead to until that tells no more of them apart. One
  whose address is taken stays, as two procedures never have the same
  address. A browser then shows the name of one for the other; a module
  with debug information keeps all. The debug information is the other targets'
  (`dwarf.nox`), with addresses of 4 bytes that start at the code
  section, and variables found through the local that holds the frame's
  address. `tests/wasm/lines.mjs` looks up an error's call stack in it.

- **Arm microcontrollers.** A program for `arm-freestanding` whose `--cpu`
  is a Cortex-M0, M0+, M1, M3, M4, M7 or M33 (`driver.chip_of`, `ir.Chip`)
  is lowered with addresses of 4 bytes, as one for WebAssembly is, and
  linked as a kernel is: the C compiler makes the start-up code
  (`Reset_Handler`, the vector table's weak handlers) and the program's C
  files, lld or GNU ld lays it out. Other processors, `-mfloat-abi=hard`,
  and a `--cflag` that asks for something else leave the whole program to
  the C compiler, as a procedure goes to it alone for a 64-bit atomic or
  for inline assembly that `t32_text.nox` doesn't know, such as the FPU's
  instructions.

  `opt_words.nox` makes 32-bit words of everything wider. A number of 64
  bits is two values from there on, so each half has a register, or none
  if nothing reads it. A float is the integer of its bits where the
  processor has no registers for it (`Chip.single`, `Chip.double`), and
  arithmetic on it is a call of the run-time ABI's (`__aeabi_dadd`), which
  std has in assembly (`lib/std/start/arm_float.s` and `arm_double.s`, and
  `arm_float_v6.s` and `arm_double_v6.s` for ARMv6-M), or libgcc's, where
  the bare-metal GCC is installed. Division of 64 bits is a call too, of
  assembly (`arm_wide.s`). `nox stack` can't measure an assembler's
  procedures, so these files say what each one takes, with the ones it
  calls: a comment `@ stack BYTES: NAMES`, which `stack.assembled` reads
  from all the assembly of a program. The step also places arguments: r0 to r3 and the stack, word by word, floats
  among them (`softfp`), so Nox and C call each other.

  Unlike the other processors, these have one generator for all modes:
  `opt_regs.nox` gives registers to the values of a debug build too, in
  which each variable still has its place in the frame: flash is small,
  and what never leaves a register needs no code to store and load it. The
  instructions have 16 or 32 bits; most of the short ones reach only r0 to
  r7 and change the flags, so the registers are given out in that order
  and `Enc.live` says where the flags hold something. With `-O small`, a
  number of more than 16 bits stands behind the code, once, and code that
  ends alike shares its end (`share.nox`, as on x86-64).

  An integer narrower than 32 bits may have anything above its bits in
  its register; `t32_above.nox` finds who reads the register whole, and only
  there it is cleared. The caller's and the callee's side of a call always
  are, as C has it.

  **ARMv6-M** (`Chip.v7` false: Cortex-M0, M0+ and M1) has little but the
  short instructions. Values only get r0 to r7, and what the last shape
  makes for the others, a shifted operand or a choice without a jump,
  isn't made. An operation can need a register to work in: `opt_regs.nox`
  tells which ones hold nothing at each instruction (`Placing.free`), and
  where none is, `t16_asm.temp` moves the value asked for last to r12, or
  to a word of the frame, until something asks for it. `t16_seen.nox`
  follows the code from one label to the next and leaves out moves, loads
  and numbers that would change nothing. A word that doesn't start at a
  multiple of 4 is a fault there (`Module.strict`), so a copy says what
  its addresses are a multiple of, and a field of a packed struct is read
  in the pieces its place allows. Division is a call
  (`compiler_rt_arm.s`, `arm_wide_v6.s`), as is counting zeros. A branch that reaches too
  far becomes a `bl`, and numbers stand between the instructions of a long
  procedure (`Enc.numbers_here`), over which it jumps.

  memcpy, memmove, memset and memcmp are a few lines of assembly
  (`lib/std/start/arm_memory.nox`, `arm_memory_v6.nox`). The encoder's
  tests compare bytes with those LLVM's assembler gave
  (`tests/compiler/t32_asm.nox`, `t16_asm.nox`, `t32_text.nox`).
  The floats' assembly is compared, bit for bit, with the same operations
  in Nox (`compiler_rt_float.nox`, which RISC-V uses):
  `tests/freestanding/float_ops.nox` and `float_ops_v6.nox`.
  `tests/freestanding/` runs its programs on QEMU's Cortex-M3 board in
  every mode, those that name it (`// chip:`) on its micro:bit too, a real
  Cortex-M0, and one whose C file calls Nox and back (`c_calls.nox`) on
  the boards of a Cortex-M4 and M7 with their FPU.

## Bootstrapping

`bin/nox` is built by a Nox compiler from the sources of the checkout:
by the previous `bin/nox`, or on a fresh checkout by a first compiler
made from the C seed (`bootstrap/seed/x86_64-{linux,windows}.c`) or from
the Python compiler. [`bootstrap/README.md`](../../bootstrap/README.md) has the commands. Two things
to know:

- `bin/nox` builds its successor, so a bug in it that stops it compiling
  the compiler (a new check that wrongly rejects code of `compiler/`, a
  miscompilation) can't be fixed by rebuilding: fix the source, then
  `sh bootstrap/build.sh --from seed`.
- A seed only has to build today's `compiler/nox.nox`. When the compiler
  starts using something the seeded compiler doesn't know, write the
  seeds again (`bin/nox run bootstrap/seeds.nox`) once the new `bin/nox` passes the tests. The
  compiler built by itself writes the same C as the compiler that built
  it (the fixpoint), so a first compiler made from a seed must lead to a
  byte-identical `nox c compiler/nox.nox`.

## Extending the language

| To add... | Edit |
|---|---|
| a keyword or symbol | `grammar/lexicon.json` (plus a `highlight` group), then `compiler/lexer.nox` or `parser.nox`, and `fmt.nox` if it changes a layout |
| a token or literal format | `grammar/lexicon.json` (`tokens`, `escapes`) and `compiler/lexer.nox` |
| a binary operator | `grammar/operators.json` (`binary` plus a `classes` entry), then its typing in `check_expr.nox` (`Checker.binary`, `fold`), its C in `cgen_expr.nox` (`Gen.binary`) and its compile-time meaning in `ctrun.nox` |
| a precedence level | `grammar/operators.json` `levels` (the order is the binding power) |
| a `struct.x` / `union.x` / `proc.x` modifier | `grammar/lexicon.json` `modifiers`, then its meaning in `decls.nox` and `types.nox` |
| a builtin numeric type | `grammar/types.json` (floats also give their `precision`) |
| a builtin member (`T.name`, `x.name`) | `grammar/types.json` `members` or `value_members` (by kind), and its declaration in `lib/builtin.nox` |
| a builtin procedure | a declaration without a value in `lib/builtin.nox` (its type and documentation), its typing in `Checker.intrinsic` (`check_call.nox`), its C in `Gen.intrinsic` (`cgen_expr.nox`), and in `ctrun.nox` if it runs at compile time |
| a method on numbers, or anything else Nox can express | `lib/builtin.nox` (every program) or `lib/std/` |
| a C type in `import("c")`, a calling convention, C compiler flags | `grammar/backend.json` (`c_types`, `callconv`, `cc`) |
| anything in `grammar/*.json` | then `bin/nox run tools/gen_grammar.nox`, which writes `compiler/grammar.nox`, and `bin/nox run tools/editors.nox` for the editor files (the tests check both are up to date) |
| a syntax node | `compiler/ast.nox` and `parser.nox`; its typed form in `typed.nox` if it needs one; `check_expr.nox` or `check_stmt.nox`; `cgen_expr.nox` or `cgen_stmt.nox`; `ctrun.nox`; and the walkers that must know every node: `lint.nox`, `fmt.nox`, `names.nox`, `tdump.nox`, `audit.nox`, `purple.nox`, `cgen_prog.nox` (`collect_*`) |
| an error or warning | where it is decided (`check_*.nox`, `lint.nox`, `purple.nox`), plus a test in `tests/errors/` or `tests/warnings/` |
| a name others would look for | a line in the tables of `guesses.nox`, and one in `GUESSES` of `tests/run.nox`; `tests/compiler/guesses.nox` checks that every name a note gives is in the library |
| a safety rule | usually `check_flow.nox`; then the [safety catalogue](safety.md) |
| runtime support code | `compiler/prelude.c` (keep everything `static`; state the program has one of is `NOX_SHARED`, and a function that keeps it is defined under `#if NOX_ONCE`) |
| library code | the file of its namespace in `lib/std/` (prefer Nox plus `extern` over compiler changes; C functions are declared in `std/libc.nox`; on Linux, a system call goes through `std/os/linux.nox`, in an `if linux { } else { }` whose `else` keeps the C library's way, so Linux code reaches no C header) |
| a Linux system call std doesn't make yet | `lib/std/os/linux.nox` (its numbers are in `linux_syscalls.nox` for every CPU: `bin/nox run tools/gen_linux_syscalls.nox` writes it from the cross compilers' `<asm/unistd.h>`), a test in `tests/std/linux.nox` |

The archived Python compiler (noxc) kept its own copy of the grammar and
is not changed: new features go into `compiler/` only.

## Testing

`bin/nox run tests/run.nox -- [filter]` builds `bin/nox` again if
`compiler/` or `lib/` changed, then runs everything (the comment at its
top has the full list), on all the processors at once (`-j N` for fewer;
`--times` says at the end which cases took longest; `--part 1/2` and
`--part 2/2` are the halves of it, for two machines):

- the `nox` blocks of `docs/learn/` and `docs/book/` (an
  `output` block right after a program must match what it prints);
- the programs of `examples/`, `playground/starters/` and `tests/lang/`
  (`test...` procedures, an `X.out` file next to `X.nox`);
- `tests/errors/` (the message of a `// error: ...` first line, and each
  `// note: ...`), `tests/warnings/`, `tests/panics/`, `tests/audit/`,
  `tests/stack/`, and `tests/std/`, the library's own tests;
- the generated files (`compiler/grammar.nox`, the editor files,
  `lib/builtin/ryu_tables.nox`) up to date, and `lib/`, `compiler/`,
  `examples/` and `tests/` in the standard format;
- the language server (`tests/ide/check.nox`, which speaks JSON-RPC to
  `bin/nox lsp`);
- `tests/std/` compiled for Windows and its C checked by clang;
- every file of `lib/` and `compiler/` checked, every procedure in it,
  whether something calls it or not;
- how the time grows: a program eight times as long, in which each
  procedure has thousands of statements, may not take 25 times as long
  to check or build, nor `nox stack` for one with a chain of f-strings.

A test file's first comment lines can set `// mode: fast`,
`// link: x.c y.s`, and for a `main` ending in an error, `// exit: 1` and
`// stderr: ...` lines. `--compiler CMD` runs the suite with another
compiler taking the same commands; `--timeout SECONDS` (default 300)
fails a case still running after that long; `--backend native` builds
the programs made for this computer with the native code generator
(default: `--backend c`, whatever the compiler would pick).

To see what a stage made of a file: `bin/nox tokens`, `ast` and `typed`
(the typed form the code generator reads), and `bin/nox c FILE` for the C.
