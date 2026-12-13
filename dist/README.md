# Release packaging

What `.github/workflows/release.yml` turns a tagged version into. Every
installer registers the `.nox` file type with its icon (a page with the
moon) on install, so file managers show it with nothing to run; the
archives' README.txt says to run `nox setup` once instead (it does the
same per user, and `nox setup --remove` undoes it).

| File | Built from | Installs |
|---|---|---|
| `nox-V-windows-x86_64-setup.exe` | `windows/nox.iss` (Inno Setup 6) | per user, no administrator: `%LOCALAPPDATA%\Programs\Nox`, bin on the user's PATH, `.nox` under `HKCU\Software\Classes` (icon `nox.exe,-2`, opened with VS Code when it is installed); uninstall undoes it all |
| `nox_V_amd64.deb`, `nox-V-1.x86_64.rpm` | `linux/nfpm.yaml` (nfpm) | `/usr/lib/nox/{bin,lib}`, `/usr/bin/nox` link, `text/x-nox` in `/usr/share/mime`, its icon in the hicolor theme; needs gcc or clang |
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

## Not done yet

- Nothing is signed. Windows SmartScreen and macOS Gatekeeper warn on
  first run; signing needs a code-signing certificate and an Apple
  Developer ID (and notarization), both paid.
- Tried so far: the .deb installs, `/usr/bin/nox run` finds its library
  through the link, and the system's MIME database answers `text/x-nox`
  for `x.nox`; removing it cleans up. The Windows installer, the macOS
  package and the whole workflow have not run yet: the first tag (or a
  test tag on a fork) is their test.
- macOS has no C seed yet: the seeds are written on Linux, where the
  standard library's C headers (`import("pthread.h")`, ...) can't be read
  for macOS. The CI's macOS job writes one (`bin/nox run bootstrap/seeds.nox --
  aarch64-macos`, uploaded as the `seed-aarch64-macos` artifact);
  once it is committed as `bootstrap/seed/aarch64-macos.c`, macOS builds
  from the seed like the others. Until then the macOS jobs start from the
  frozen Python compiler (`build.sh --from python`, about 1.5 minutes).
- Linux is built on Ubuntu 22.04 (glibc 2.35), so older systems need the
  source. Linux on ARM, Intel Macs and Windows on ARM can follow
  (GitHub has ARM runners; the compiler cross-writes C for any target).
- A Homebrew formula, a winget manifest and an AUR package would be
  usual next steps; none of them can show file icons.
- `nox version` prints the version, from `VERSION` in `compiler/nox.nox`;
  the release workflow stops when the tag doesn't match it, so a release
  bumps that line first.
