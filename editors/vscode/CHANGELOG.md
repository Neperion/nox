# Changelog

## Unreleased

- When a file is edited, or changed by another program, the errors and
  colors of the other open files that use it are brought up to date.
- Only what was typed is sent to the language server, and only the colors
  that changed come back.

## 0.9.0

The first public version, released with Nox 0.x.

- Errors and warnings as you type, from the Nox language server (`nox lsp`).
- TextMate and semantic highlighting, also in ```` ```nox ```` blocks of
  Markdown files.
- Go to Definition, Find All References, hover, Outline, Go to Symbol in
  Workspace and Show Call Hierarchy.
- Completion, signature help, Rename, quick fixes, snippets and Format
  Document.
- Run, Run test and Debug code lenses, and the matching commands.
- The Nox icon for the extension and for `.nox` files.
- When the compiler can't be run, requests get an empty answer (no
  endless "Loading..." on hover) and a warning offers to set `nox.path`;
  the compiler is also looked for where the installers put it.
