Nox is a low-level programming language for the places C goes: operating systems, microcontrollers, games, tools, and libraries other languages call. This is a build of the compiler, its standard library and its language server.

**This is a development build.** The language and the standard library still change from one build to the next, and nothing is promised to keep working. [CHANGELOG.md](https://github.com/Neperion/nox/blob/vVERSION/CHANGELOG.md) says what changed.

## Which file

| System | Installer | Archive |
|---|---|---|
| Windows, x86-64 | `windows-x86_64-setup.exe` | `windows-x86_64.zip` |
| Debian 12+, Ubuntu 22.04+ | `amd64.deb`, `arm64.deb` | `linux-x86_64.tar.gz`, `linux-aarch64.tar.gz` |
| Fedora, openSUSE | `x86_64.rpm`, `aarch64.rpm` | the same |
| macOS 13+, Apple silicon | `macos-aarch64.pkg` | `macos-aarch64.tar.gz` |

An installer puts `nox` on your `PATH`. With an archive, unpack it and put its `bin` folder on your `PATH`; its `README.txt` has the details.

Programs that use no C are built without a C compiler on Windows and on x86-64 Linux. For the others (C headers, C files, most other targets), and on other systems, Nox needs one:

- **Windows**: install [MSYS2](https://www.msys2.org/), then run `pacman -S mingw-w64-ucrt-x86_64-gcc` in its UCRT64 terminal. Nox finds it in `C:\msys64` by itself.
- **Linux**: gcc or clang. The packages install one.
- **macOS**: `xcode-select --install`.

## The first start

The files aren't signed, so Windows and macOS warn about them:

- **Windows**: in the SmartScreen window, choose *More info*, then *Run anyway*.
- **macOS, installer**: after the warning, open System Settings > Privacy & Security and choose *Open Anyway*.
- **macOS, archive**: run `xattr -dr com.apple.quarantine nox-VERSION` on the unpacked folder.

`SHA256SUMS` has the checksum of every file.

Then try the [tour](https://neperion.github.io/noxlang/learn/tour.html) or the [book](https://neperion.github.io/noxlang/book/index.html). For VS Code, Kate, Neovim, Helix and Zed, see [the editor setup](https://github.com/Neperion/nox/blob/vVERSION/docs/reference/tooling.md). Please report what breaks in the [issues](https://github.com/Neperion/nox/issues).
