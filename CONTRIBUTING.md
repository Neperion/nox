# Contributing to Nox

Thanks for looking. Nox is a young language with one maintainer, so this
page says what helps most and how changes get in.

## What helps most

1. **Miscompilations and crashes.** A program the compiler accepts but builds
   wrong, or a compiler panic. The smallest program that shows it is worth
   more than any fix. Use the "Miscompilation" issue template.
2. **Bugs in the standard library, the tools or the docs.** A code block in
   the docs that doesn't compile is a bug too.
3. **Friction reports.** If something in Nox was harder than it should be,
   say what you tried and what you expected. Reports like these shaped most
   of the language (docs/reference/friction.md).

## Language changes

The language's design is decided by the maintainer. Proposals are welcome
as issues ("Language proposal" template): describe the problem first, with
real code, then the change, what other languages do, and what it costs.
Please don't open a pull request for a language change before the proposal
is accepted.

## AI-written contributions

Nox itself is written with the help of an AI model (Claude): the maintainer
designs the language and decides every change, and much of the code and
documentation is written with Claude. Contributions written with AI tools
are welcome on the same terms:

- **Say so** in the pull request or issue: which parts, and which tool.
- **Understand what you send.** You should be able to explain every line
  and answer review questions without asking the tool again.
- **Test it like any other change.** A test that fails without the change is
  required either way.

Reports and proposals written by an AI on its own, without a person who has
checked them, will be closed.

## Building and testing

Building needs a C compiler (gcc or clang) and nothing else; the test
suite and the tools in `tools/` are Nox programs that `bin/nox` runs.

```
sh bootstrap/build.sh                  # bin/nox, from the C seed the first time
bin/nox run tests/run.nox              # the whole suite (a few minutes)
bin/nox run tests/run.nox -- tour      # only the cases whose name contains "tour"
```

The suite rebuilds `bin/nox` when `compiler/` or `lib/` changed. Some cases
need extra tools and are skipped without them: clang and qemu-system-arm
(bare-metal tests), wasmtime and a wasm32-wasi C library (Wasm tests), node
(JavaScript glue), gdb (debugger tests). The report says `SKIP` and why
for each, and counts them apart from the passes. CI runs all of them.

A change to the compiler must keep the compiler able to build itself: after
`sh bootstrap/build.sh`, build once more and compare. If your change
needs the new compiler to compile itself, regenerate the seeds with
`bin/nox run bootstrap/seeds.nox` in a separate commit.

## Where things are

- `compiler/`: the compiler, in Nox (`nox.nox` is the command line).
  docs/reference/internals.md is the map.
- `lib/`: the standard library.
- `grammar/`: tokens, operators and types as data; `tools/gen_grammar.nox`
  turns them into `compiler/grammar.nox`.
- `bootstrap/`: the C seeds, `build.sh`, `build.cmd` and `seeds.nox`
  (bootstrap/README.md).
- `editors/`: the VS Code extension and the Kate syntax file;
  `tools/editors.nox` keeps their keyword lists in sync with `grammar/`.
- `tests/`: `run.nox` and the test programs. Error tests state the expected
  first error in a `// error:` comment.
- `changes/`: a changelog entry per pull request, until a release.
- `docs/`: the book, the tour and the reference. Their `nox` code blocks are
  tests; mark an excerpt with `<!-- fragment -->` on the line before it.
  Lines that only make the example a whole program (the imports, a `main`
  around it) can start with `# `: the website hides them behind an eye
  button, and the tests and the playground get them without the mark.

## Pull requests

- One topic per pull request, with a test that fails without it.
- Run `bin/nox fmt` on the files you touched.
- If a user of Nox can notice the change, describe it in a new file in
  `changes/` ([changes/README.md](changes/README.md)). Don't edit
  `CHANGELOG.md`: a release puts the files together there.
- Say in the description what you changed and why; link the issue.
- The first compiler, in Python (noxc), is archived: changes go into
  `compiler/` only.
- The website, its blogs and the playground page are in the noxlang
  repository, the tree-sitter grammar in tree-sitter-nox: send changes to
  them there.

## Labels

The same labels are in every repository of the project. If you can't set
them on GitHub, the maintainer does it for you.

Each issue and pull request has one label for its kind, the first that fits:

| Label | For |
|---|---|
| `miscompilation` | a program that builds and gives a wrong result |
| `bug` | anything else that doesn't work: a crash, a wrong error, a correct program refused |
| `proposal` | an issue that asks for a change to the language |
| `performance` | faster, smaller or less memory, with the same results |
| `enhancement` | something new, or something made better |
| `docs` | only documentation, examples or the website's text |
| `internal` | tests, CI, tools and clean-ups that no user notices |

In this repository it also has the part it is about: `compiler` (with its
commands), `std`, `gpu kernels` or `editor`. `docs` and `internal` need none.

A pull request has these as well where they are true:

- `breaking`: programs that worked before may have to change.
- `merge after another`: another pull request has to be merged first. The
  description says which. Take the label off once that one is merged.
- `part of another`: a larger open pull request contains this one, so only
  the larger one needs to be merged. The description says which.

## Conduct

Everyone taking part follows the [code of conduct](CODE_OF_CONDUCT.md).
