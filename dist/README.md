# Release packaging

What `.github/workflows/release.yml` turns a tagged version into. A pull
request that touches this folder or the workflow builds and installs the
same files without making a release. Every
installer registers the `.nox` file type with its icon (a page with the
moon) on install, so file managers show it with nothing to run; the
archives' README.txt says to run `nox setup` once instead (it does the
same per user, and `nox setup --remove` undoes it).

| File | Built from | Installs |
|---|---|---|
| `nox-V-windows-x86_64-setup.exe` | `windows/nox.iss` (Inno Setup 6) | per user, no administrator: `%LOCALAPPDATA%\Programs\Nox`, bin on the user's PATH, `.nox` under `HKCU\Software\Classes` (icon `nox.exe,-2`, opened with VS Code when it is installed); uninstall undoes it all |
| `nox_V_amd64.deb`, `nox-V-1.x86_64.rpm`, and `arm64`, `aarch64` | `linux/nfpm.yaml` (nfpm) | `/usr/lib/nox/{bin,lib}`, `/usr/bin/nox` link, `text/x-nox` in `/usr/share/mime`, its icon in the hicolor theme; needs gcc or clang |
| `nox-V-macos-aarch64.pkg` | `macos/build-pkg.sh` (pkgbuild, productbuild) | `/usr/local/nox/{bin,lib}`, `/etc/paths.d/nox` (PATH, as Go does), `/Applications/Nox.app`, whose Info.plist declares the `.nox` type and its icon: macOS gives file types icons only through an app |
| `nox-V-OS-ARCH.tar.gz`, `.zip` | the workflow | nothing: unpack, put `bin` on the PATH, `nox setup` once (`archive/README.txt`) |

Each one holds `bin/nox` and the standard library `lib/` next to it (the
compiler looks for `lib` beside its own file, symbolic links followed),
LICENSE and THIRD_PARTY.md. The Windows ones also hold
`libwinpthread-1.dll`, which MSYS2's gcc links nox.exe with, and its
licence in `licenses/`.

The icons come from the brand kit: `bootstrap/windows/nox.rc` puts the
app icon and the file icon in nox.exe; `compiler/setup.nox` embeds the
file icon's SVG for Linux; `macos/Nox.app/Contents/Resources` has both as
`.icns`.

## Making a release

1. Set `VERSION` in `compiler/version.nox`, and run
   `bin/nox run tools/changelog.nox -- 0.1.0-dev.1`, which puts the entries
   of `changes/` in CHANGELOG.md under that version and today's date.
2. Look over `release-notes.md`, the text of the release (the workflow puts
   the version in for `VERSION`).
3. When that is on main and CI is green, push the tag: `git tag v0.1.0-dev.1
   && git push origin v0.1.0-dev.1`. The workflow stops when the tag isn't
   the compiler's version, and makes a draft release, marked as a
   pre-release when the version has a `-`.
4. Look at the draft on GitHub and publish it.
5. On main, raise `VERSION` to the next `-dev.N`.

## Not done yet

- Nothing is signed. Windows SmartScreen and macOS Gatekeeper warn on
  first run; signing needs a code-signing certificate and an Apple
  Developer ID (and notarization), both paid.
- The workflow installs the x86-64 packages on Debian, Ubuntu and Fedora,
  the Windows installer and the macOS package, and runs a program with
  each. Not tried there: the icons themselves, the aarch64 packages'
  install, and macOS older than 15.
- The macOS seed is written on a Mac (`bin/nox run bootstrap/seeds.nox --
  aarch64-macos`), since the standard library's C headers
  (`import("pthread.h")`, ...) can't be read for macOS on Linux; the
  others are written on Linux.
- The compiler for Linux is a static program without the C library: it
  runs on any distribution for its processor. Intel Macs and Windows on ARM can follow (the compiler
  cross-writes C for any target).
- A Homebrew formula, a winget manifest and an AUR package would be
  usual next steps; none of them can show file icons.
