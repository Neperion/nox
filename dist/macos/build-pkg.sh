#!/bin/sh
# The macOS installer of Nox, out/nox-VERSION-macos-aarch64.pkg, built on a
# Mac by .github/workflows/release.yml from the staged release in stage/
# (stage/bin/nox, stage/lib/), from the repository's top folder:
#
#   sh dist/macos/build-pkg.sh 0.1.0
#
# It installs the compiler and its library in /usr/local/nox, puts
# /usr/local/nox/bin on every shell's PATH (/etc/paths.d/nox, as Go's
# installer does), and Nox.app in /Applications: a small app whose
# Info.plist declares the .nox file type with its icon, the only way macOS
# gives a file type an icon. Not signed: that needs an Apple Developer ID.
set -eu
version=${1:?usage: sh dist/macos/build-pkg.sh VERSION}
here=$(cd "$(dirname "$0")" && pwd)
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
root=$work/root

mkdir -p "$root/usr/local/nox" "$root/Applications" "$root/private/etc/paths.d" "$work/packages"
cp -R stage/bin stage/lib LICENSE THIRD_PARTY.md "$root/usr/local/nox/"
echo /usr/local/nox/bin > "$root/private/etc/paths.d/nox"
cp -R "$here/Nox.app" "$root/Applications/"
sed -i '' "s/VERSION/$version/g" "$root/Applications/Nox.app/Contents/Info.plist"
chmod 755 "$root/usr/local/nox/bin/nox" "$root/Applications/Nox.app/Contents/MacOS/Nox"
cp -R "$here/scripts" "$work/scripts"
chmod 755 "$work/scripts/"*

# Nox.app goes to /Applications, never "relocated" to a copy found elsewhere
pkgbuild --analyze --root "$root" "$work/components.plist"
plutil -replace 0.BundleIsRelocatable -bool NO "$work/components.plist"
pkgbuild --root "$root" --install-location / --component-plist "$work/components.plist" \
    --scripts "$work/scripts" --identifier dev.noxlang.nox --version "$version" \
    "$work/packages/nox.pkg"

mkdir -p "$work/resources" out
cp LICENSE "$work/resources/LICENSE.txt"
cp "$here/conclusion.txt" "$work/resources/"
sed "s/VERSION/$version/" "$here/distribution.xml" > "$work/distribution.xml"
productbuild --distribution "$work/distribution.xml" --resources "$work/resources" \
    --package-path "$work/packages" "out/nox-$version-macos-aarch64.pkg"
echo "wrote out/nox-$version-macos-aarch64.pkg"
