# Nox for Visual Studio Code

Rich language support for the [Nox programming language](https://neperion.github.io/noxlang/):
errors as you type, navigation, completion, formatting, and running,
testing and debugging from the editor. Everything that needs the compiler
comes from the Nox language server, `nox lsp`, which ships with the
compiler, so the extension always agrees with the Nox you build with.

## Features

- **Errors as you type.** The open file is checked a moment after you stop
  typing and on save, like `nox check` does. You see every error, not just
  the first, underlined in the editor and listed in the Problems panel.
  The other open files that use it are checked a moment later, saved or
  not, and when another program changes a file (`git checkout`).
- **Highlighting.** A TextMate grammar for instant colors, and semantic
  highlighting from the compiler for types, procedures, methods,
  parameters, constants, fields and variants, where they are declared and
  where they are used. ```` ```nox ```` blocks in Markdown files are
  highlighted too, in the editor and in the preview.
- **Navigation.** Go to Definition (also into the standard library), Find
  All References, hover with the type, value and comments of a name, the
  Outline and breadcrumbs, Go to Symbol in Workspace, and Show Call
  Hierarchy.
- **Editing.** Completion, signature help, Rename, snippets, and Format
  Document (or format on save) in the standard Nox format.
- **Quick fixes.** One keystroke (Ctrl+.) writes the `&`, `mut&` or `*`
  that an error asks for, or marks an unused name with `_`.
- **Run, test and debug.** **Run** and **Debug** appear above `main`, and
  **Run test** above each `test...` procedure. Debug builds carry the Nox
  line numbers, so breakpoints go in your `.nox` files and stepping
  follows the Nox source.

## Quick start

1. [Install Nox](https://neperion.github.io/noxlang/install.html), so that `nox` is on
   your `PATH`.
2. Install this extension.
3. Open a `.nox` file. The language server starts by itself, and the
   **Nox** output channel shows its log.

## Requirements

- Visual Studio Code 1.85 or newer.
- The Nox compiler. Without it, you still get the TextMate colors.
- For debugging only: Microsoft's
  [C/C++ extension](https://marketplace.visualstudio.com/items?itemName=ms-vscode.cpptools)
  and gdb. On Windows, gdb comes from MSYS2:
  `pacman -S mingw-w64-ucrt-x86_64-gdb`.

## Settings

| Setting | Default | What it does |
| --- | --- | --- |
| `nox.path` | empty | The compiler to use. Empty: `bin/nox` of the Nox folder, else `nox` on the `PATH`. |
| `nox.root` | empty | A Nox folder (a checkout with `bin/nox`). Empty: found from the file's location. |
| `nox.diagnostics` | `true` | Show errors and warnings as you type. |
| `nox.codeLens` | `true` | Show **Run**, **Debug** and **Run test** above procedures. |
| `nox.gdb` | empty | The gdb used for debugging. Empty: `gdb` on the `PATH`. |

## Commands

| Command | What it does |
| --- | --- |
| **Nox: Run File** | Builds and runs the current file. |
| **Nox: Run Tests in File** | Runs the file's `test...` procedures. |
| **Nox: Debug File** | Builds the file with debug info and starts gdb on it. |
| **Nox: Restart Language Server** | Restarts `nox lsp`, for example after rebuilding the compiler. |

## Colors

Labels (`@outer`) also carry the scope `constant.character.escape.label.nox`,
so that themes color them like string escapes. To pick your own color:

```json
"editor.tokenColorCustomizations": {
    "textMateRules": [{ "scope": "constant.character.escape.label.nox", "settings": { "foreground": "#E5A64B" } }]
}
```

## Other editors

`nox lsp` works with any editor that speaks the Language Server Protocol.
Setups for Neovim, Helix, Zed and Kate are in
[the tooling reference](https://neperion.github.io/noxlang/reference/tooling.html#editors).

## Working on the extension

In a checkout of Nox, install or update the extension from the
repository root with `bin/nox run tools/editors.nox -- --install`, then run
**Developer: Reload Window**. The first install also copies
`workspace-tasks.json` to the repository's `.vscode/tasks.json`
(**nox: run file** is Ctrl+Shift+B). The keyword, type and escape lists
in `syntaxes/nox.tmLanguage.json` are generated from `grammar/*.json` by
`tools/editors.nox`; the rest of the grammar is written by hand.

## License

MIT. The Nox logo and icons are CC0.
