# Changes not released yet

Each pull request that changes something a user of Nox can notice adds
**one new file** here, and leaves `CHANGELOG.md` alone. Two pull requests
then never edit the same lines, so they don't conflict.

Name the file after the change (your branch's name works):
`changes/unix-sockets.md`. It holds the entry as `CHANGELOG.md` will show
it, one list item or more:

```
- **What changed, in a sentence.** (#93) What it does now, what it did
  before, and for a breaking change how to update your code. Lines after
  the first are indented by two spaces.
```

A fix to a change that isn't released yet edits that change's file. An
internal change (a refactoring, a test, CI) needs no file.

```
bin/nox run tools/changelog.nox                            print the entries together
bin/nox run tools/changelog.nox -- --check                 check the files' form (the test suite does)
bin/nox run tools/changelog.nox -- 0.1.0-dev.1 2026-12-22  release: see below
```

The last one is for the commit that prepares a release. It puts the
entries (by file name), and whatever `CHANGELOG.md` has under
"Unreleased", under a heading for that version, and deletes the files.
Without a date it takes today's (UTC).
