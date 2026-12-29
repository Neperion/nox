Nox VERSION, the compiler, its standard library and the language server.
https://neperion.github.io/noxlang/

Unpack this folder anywhere, then put its bin folder on your PATH:

  Linux, macOS:  export PATH="$PWD/bin:$PATH"   (in ~/.profile to keep it)
  Windows:       Settings > System > About > Advanced system settings >
                 Environment Variables > Path > New: the bin folder

Then, once, to show .nox files with the Nox icon in your file manager:

  nox setup              (nox setup --remove takes it back)

A program that uses no C is built without a C compiler on Windows and on
x86-64 Linux. For the others, and on other systems, Nox needs one:

  Linux:    gcc or clang from your distribution (apt install gcc, dnf install gcc)
  macOS:    xcode-select --install
  Windows:  MSYS2's gcc (https://www.msys2.org/, then in its UCRT64
            terminal: pacman -S mingw-w64-ucrt-x86_64-gcc)

First program:  nox run hello.nox
Editor support: the "Nox" extension for VS Code, or `nox lsp` in any editor
that speaks the Language Server Protocol.

Nox is MIT-licensed (LICENSE); THIRD_PARTY.md lists the parts that come
from elsewhere, with their licences (licenses/ on Windows: MSYS2's
winpthreads, which nox.exe needs).
