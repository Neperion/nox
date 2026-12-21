- **Constant tables build with gcc 11 and 12** (Ubuntu 22.04, Debian 12).
  A top-level constant holding structs or arrays inside others was written
  as nested compound literals, which gcc takes in a static variable's
  initializer only from version 13 on ("initializer element is not
  constant"). It is now plain braces, which every C compiler takes.
- **Release files for each system.** Installers and archives for Windows,
  Linux (x86-64 and ARM) and macOS, made and tried by
  `.github/workflows/release.yml`.
