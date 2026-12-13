#!/bin/sh
# Builds the Nox compiler, compiler/nox.nox, into bin/nox, where it finds
# the standard library (../lib). Needs a C compiler and nothing else.
#
#   sh bootstrap/build.sh                 bin/nox from whatever is there
#   sh bootstrap/build.sh --from seed     start again from the C seed
#   sh bootstrap/build.sh --from python   start again from the Python compiler
#
# An existing bin/nox rebuilds itself when compiler/ or lib/ changed since
# it was built. Without one, the C compiler builds the seed of this machine
# (bootstrap/seed/ARCH-OS.c) into a first compiler, and that one builds
# bin/nox from the sources of the checkout, with run-time checks (-O safe).
# A machine without a seed (or `--from python`) gets its first compiler
# from the frozen Python compiler, cloned as bootstrap/noxc (PYTHON names
# the interpreter, default python3). CC names the C compiler (default: the
# first of gcc, cc and clang). On Windows, run it from an MSYS2 shell, or
# use bootstrap\build.cmd.
set -eu

say() { printf 'build: %s\n' "$*" >&2; }
usage() { say 'usage: sh bootstrap/build.sh [--from seed|python]'; exit 2; }

from=
case $# in
    0) ;;
    1) case $1 in
           --from=seed) from=seed ;;
           --from=python) from=python ;;
           -h|--help) sed -n '2,18p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
           *) usage ;;
       esac ;;
    2) [ "$1" = --from ] || usage
       case $2 in
           seed|python) from=$2 ;;
           *) usage ;;
       esac ;;
    *) usage ;;
esac

cd "$(dirname "$0")/.."

case $(uname -m) in
    x86_64|amd64) arch=x86_64 ;;
    aarch64|arm64) arch=aarch64 ;;
    *) arch=$(uname -m) ;;
esac
exe=
case $(uname -s) in
    Linux) os=linux ;;
    Darwin) os=macos ;;
    MINGW*|MSYS*|CYGWIN*) os=windows; exe=.exe ;;
    *) os=$(uname -s | tr '[:upper:]' '[:lower:]') ;;
esac
nox=bin/nox$exe

work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT INT TERM

# On Windows, nox.exe's icon (bootstrap/windows/nox.rc) as an object file
# for the link, made by windres (MinGW's, or LLVM's); elsewhere, or without
# windres, nothing (nox.exe then has the default icon).
icon() {
    [ "$os" = windows ] || return 0
    windres=$(command -v windres || command -v llvm-windres || true)
    if [ -z "$windres" ]; then
        say 'no windres: nox.exe keeps the default icon'
    elif "$windres" -I bootstrap/windows bootstrap/windows/nox.rc -O coff -o "$work/nox-icon.o"; then
        echo "$work/nox-icon.o"
    else
        say 'windres failed: nox.exe keeps the default icon'
    fi
}

# $1 builds compiler/nox.nox into bin/nox, through bin/nox.new so that a
# failed build leaves bin/nox as it was.
self_build() {
    rm -f bin/nox.old*"$exe" 2>/dev/null || true    # set aside by an earlier build
    obj=$(icon)
    "$1" build compiler/nox.nox $obj -O safe -o "bin/nox.new$exe" || return 1
    if ! mv -f "bin/nox.new$exe" "$nox" 2>/dev/null; then
        # Windows: a running nox.exe (the editor's `nox lsp`) can't be
        # replaced, but it can be renamed; the next build deletes it
        n=0
        while [ -e "bin/nox.old$n$exe" ]; do n=$((n + 1)); done
        mv "$nox" "bin/nox.old$n$exe"
        mv "bin/nox.new$exe" "$nox"
    fi
}

# Whether bin/nox is missing or older than one of its sources.
stale() {
    [ ! -e "$nox" ] && return 0
    [ -n "$(find compiler lib \( -name '*.nox' -o -name '*.c' \) -newer "$nox" | head -n 1)" ]
}

if [ -z "$from" ] && [ -e "$nox" ]; then
    if ! stale; then
        say "$nox is up to date"
        exit 0
    fi
    say "$nox builds compiler/nox.nox (compiler/ or lib/ changed)"
    self_build "$nox" || { say "$nox failed to build the compiler"; exit 1; }
    say "$nox is up to date"
    exit 0
fi

first=bin/nox-stage0$exe
mkdir -p bin

# The first compiler from the frozen Python compiler (noxc,
# cloned as bootstrap/noxc), with -O fast.
from_python() {
    if [ ! -f bootstrap/noxc/__main__.py ]; then
        say 'no Python compiler: clone it with'
        say '  git clone https://github.com/Neperion/noxc bootstrap/noxc'
        return 1
    fi
    python=${PYTHON:-python3}
    say "the Python compiler (bootstrap/noxc) builds a first compiler"
    PYTHONPATH="bootstrap${PYTHONPATH:+:$PYTHONPATH}" "$python" -m noxc build compiler/nox.nox -O fast -o "$first"
}

# The first compiler from the C seed of this machine.
from_seed() {
    seed=bootstrap/seed/$arch-$os.c
    if [ ! -f "$seed" ] && [ -f "$seed.xz" ]; then
        xz -dc "$seed.xz" > "$work/seed.c"
        seed=$work/seed.c
    fi
    if [ ! -f "$seed" ]; then
        say "no seed for $arch-$os yet (bootstrap/seed/)"
        return 2
    fi
    cc=${CC:-}
    if [ -z "$cc" ]; then
        for c in gcc cc clang; do
            if command -v "$c" > /dev/null 2>&1; then cc=$c; break; fi
        done
    fi
    [ -n "$cc" ] || { say 'no C compiler found (gcc, cc or clang; or set CC)'; return 1; }

    # The C compiler's options are on the third line of the seed, with SEED
    # for the file and OUT for the executable. The first compiler goes in
    # bin/, so that it finds ../lib.
    flags=$(head -n 8 "$seed" | sed -n 's/^ \* Build: cc //p')
    [ -n "$flags" ] || { say "$seed has no Build: line"; return 1; }
    set --
    for word in $flags; do
        case $word in
            SEED) word=$seed ;;
            OUT) word=$first ;;
        esac
        set -- "$@" "$word"
    done
    say "$cc builds the C seed ($arch-$os)"
    "$cc" "$@" || { say 'the C compiler failed on the seed'; return 1; }
}

case $from in
    python) from_python || { say 'no first compiler: nothing built'; exit 1; } ;;
    *)
        status=0
        from_seed || status=$?
        if [ "$status" = 2 ] && [ -z "$from" ]; then
            say 'building a first compiler with the frozen Python compiler instead'
            if from_python; then status=0; else status=1; fi
        fi
        [ "$status" = 0 ] || { say 'no first compiler: nothing built'; exit 1; }
        ;;
esac
say 'the first compiler builds compiler/nox.nox into bin/nox'
if self_build "$first"; then
    rm -f "$first"
    say "$nox is up to date"
else
    rm -f "$first"
    say 'the first compiler failed to build the compiler'
    exit 1
fi
