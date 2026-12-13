"""Builds the Nox compiler, compiler/nox.nox, into bin/nox (bin/nox.exe on
Windows), where it finds the library (../lib).

    python bootstrap/build.py             bin/nox from what is there (below)
    python bootstrap/build.py --from seed     from the C seed of this machine
    python bootstrap/build.py --from python   from the Python compiler
    python bootstrap/build.py --seeds     write the C seeds (bootstrap/seed/)
    python bootstrap/build.py --seeds aarch64-macos   only that one (on a Mac)

sh bootstrap/build.sh (bootstrap\build.cmd on Windows) builds bin/nox from
the seed with a C compiler alone; this script adds the Python compiler
and the writing of seeds.

By default an existing bin/nox builds the new one (when compiler/ or lib/
changed since it was built); without one, the C seed of this machine
(bootstrap/seed/ARCH-OS.c, built by the C compiler alone) or, for a
machine without a seed, the Python compiler (a clone of
nox-bootstrap-py in bootstrap/noxc) builds a first compiler, and that one builds bin/nox. The result is always a
compiler built by the Nox compiler from today's sources, with run-time
checks (`-O safe`).

The seeds are compiler/nox.nox as C, one per target (the C differs
between systems: `long`, the Windows API, ...). Write them again when the
compiler starts using something an older compiler doesn't know: the seed
must be able to build compiler/nox.nox. The Python compiler is frozen:
it builds compiler/nox.nox as it was when the seeds were made, and is
kept to rebuild a seed without trusting one (and for machines without a
seed); new language features go into compiler/ only.
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import platform
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BOOTSTRAP = os.path.join(ROOT, 'bootstrap')
SEEDS = os.path.join(BOOTSTRAP, 'seed')
EXE = '.exe' if os.name == 'nt' else ''
NOX = os.path.join(ROOT, 'bin', 'nox' + EXE)
SEED_TARGETS = ['x86_64-linux', 'x86_64-windows']
MODE = 'safe'                     # bin/nox: run-time checks, -O3


def say(text: str):
    print(f'build: {text}', file=sys.stderr, flush=True)


def run(argv: list[str], **kw) -> bool:
    r = subprocess.run(argv, cwd=ROOT, **kw)
    return r.returncode == 0


def sources() -> list[str]:
    """What bin/nox is built from: compiler/ and lib/."""
    out = []
    for d in ('compiler', 'lib'):
        for base, _, files in os.walk(os.path.join(ROOT, d)):
            out += [os.path.join(base, f) for f in files if f.endswith(('.nox', '.c'))]
    return out


def stale() -> bool:
    """Whether bin/nox is missing or older than one of its sources."""
    if not os.path.exists(NOX):
        return True
    built = os.path.getmtime(NOX)
    return any(os.path.getmtime(p) > built for p in sources())


def host_target() -> str | None:
    """ARCH-OS of this machine, as the seeds are named."""
    machine = platform.machine().lower()
    arch = {'amd64': 'x86_64', 'x86_64': 'x86_64', 'arm64': 'aarch64', 'aarch64': 'aarch64'}.get(machine)
    system = {'win32': 'windows', 'linux': 'linux', 'darwin': 'macos'}.get(sys.platform)
    return f'{arch}-{system}' if arch and system else None


def c_compiler() -> str | None:
    for cc in ('gcc', 'cc', 'clang'):
        if shutil.which(cc):
            return cc
    return None


def windows_icon(tmpdir: str) -> list[str]:
    """On Windows, nox.exe's icon (bootstrap/windows/nox.rc) as an object
    file for the link, made by windres (MinGW's, or LLVM's); nothing
    elsewhere, or without windres (nox.exe then has the default icon)."""
    if os.name != 'nt':
        return []
    tool = shutil.which('windres') or shutil.which('llvm-windres')
    if tool is None:
        say('no windres: nox.exe keeps the default icon')
        return []
    rc = os.path.join(BOOTSTRAP, 'windows')
    obj = os.path.join(tmpdir, 'nox-icon.o')
    if not run([tool, '-I', rc, os.path.join(rc, 'nox.rc'), '-O', 'coff', '-o', obj]):
        say('windres failed: nox.exe keeps the default icon')
        return []
    return [obj]


def self_build(compiler: str, out: str) -> bool:
    """`compiler` builds compiler/nox.nox into `out`, through a temporary
    file so that a failed build leaves `out` as it was."""
    os.makedirs(os.path.dirname(out), exist_ok=True)
    for old in glob.glob(out + '.old*' + EXE):
        try:
            os.remove(old)                  # set aside by an earlier build
        except OSError:
            pass                            # still running
    tmp = out + '.new' + EXE
    with tempfile.TemporaryDirectory() as res:
        if not run([compiler, 'build', 'compiler/nox.nox', *windows_icon(res), '-O', MODE, '-o', tmp]):
            return False
    try:
        os.replace(tmp, out)
    except PermissionError:
        # Windows: a running compiler (the editor's `nox lsp`) can't be
        # overwritten, but it can be renamed; the next build deletes it
        n = 0
        while os.path.exists(f'{out}.old{n}{EXE}'):
            n += 1
        os.replace(out, f'{out}.old{n}{EXE}')
        os.replace(tmp, out)
    return True


def seed_flags(path: str) -> list[str] | None:
    """The C compiler's options written on the `Build:` line of a seed."""
    with open(path, encoding='utf-8') as f:
        for _ in range(8):
            line = f.readline()
            if line.startswith(' * Build: cc '):
                return line.split()[3:]
    return None


def from_seed(first: str) -> bool:
    target = host_target()
    seed = os.path.join(SEEDS, f'{target}.c')
    cc = c_compiler()
    packed = not os.path.exists(seed) and os.path.exists(seed + '.xz')
    if target is None or not (os.path.exists(seed) or packed) or cc is None:
        say(f'no seed for {target or "this machine"}' if cc else 'no C compiler (gcc, cc or clang) found')
        return False
    with tempfile.TemporaryDirectory() as tmp:
        if packed:                      # ARCH-OS.c.xz: a seed kept compressed
            import lzma
            with lzma.open(seed + '.xz', 'rb') as f, open(os.path.join(tmp, 'seed.c'), 'wb') as out:
                shutil.copyfileobj(f, out)
            seed = os.path.join(tmp, 'seed.c')
        flags = seed_flags(seed) or []
        say(f'{cc} {os.path.relpath(seed, ROOT)} (the C seed)')
        args = [seed if a == 'SEED' else first if a == 'OUT' else a for a in flags]
        return run([cc, *args])


def from_python(first: str) -> bool:
    if not os.path.isfile(os.path.join(BOOTSTRAP, 'noxc', '__main__.py')):
        say('no Python compiler: clone it with')
        say('  git clone https://github.com/Neperion/nox-bootstrap-py bootstrap/noxc')
        return False
    say('the Python compiler (bootstrap/noxc) builds a first compiler')
    env = dict(os.environ, PYTHONPATH=BOOTSTRAP + os.pathsep + os.environ.get('PYTHONPATH', ''))
    return run([sys.executable, '-m', 'noxc', 'build', 'compiler/nox.nox', '-O', 'fast', '-o', first], env=env)


def build(how: str = 'auto', quiet: bool = False) -> bool:
    """Makes bin/nox current; False after a message."""
    if how == 'auto' and os.path.exists(NOX):
        if not stale():
            return True
        if not quiet:
            say('bin/nox builds compiler/nox.nox (compiler/ or lib/ changed)')
        if self_build(NOX, NOX):
            return True
        say('bin/nox failed to build the compiler')
        return False
    first = os.path.join(ROOT, 'bin', 'nox-stage0' + EXE)      # in bin/, so it finds ../lib
    os.makedirs(os.path.dirname(first), exist_ok=True)
    ok = (how in ('auto', 'seed') and from_seed(first)) or (how in ('auto', 'python') and from_python(first))
    if not ok:
        say('no first compiler: nothing built')
        return False
    say('the first compiler builds compiler/nox.nox into bin/nox')
    ok = self_build(first, NOX)
    os.remove(first)
    return ok


def link_libs(code: str) -> list[str]:
    """The `/* Link with: -lx -ly */` line of C written by the compiler."""
    for line in code.splitlines()[:4]:
        if line.startswith('/* Link with: '):
            return line[len('/* Link with: '):-len(' */')].split()
    return []


def write_seeds(targets: list[str]) -> int:
    """bootstrap/seed/TARGET.c for each target, by bin/nox. A macOS seed
    must be written on a Mac: its C comes from the system's headers."""
    if not build():
        return 1
    os.makedirs(SEEDS, exist_ok=True)
    with open(os.path.join(ROOT, 'grammar', 'backend.json'), encoding='utf-8') as f:
        cc = json.load(f)['cc']
    for target in targets:
        with tempfile.TemporaryDirectory() as tmp:
            c = os.path.join(tmp, 'nox.c')
            if not run([NOX, 'c', 'compiler/nox.nox', '-O', 'fast', '--target', target, '-o', c]):
                return 1
            with open(c, encoding='utf-8') as f:
                code = f.read()
        # the libraries of its `extern "lib"` declarations (ws2_32 on Windows)
        libs = cc['libs'] + link_libs(code)
        flags = ' '.join(cc['flags'] + ['-w', '-O1', 'SEED', '-o', 'OUT'] + libs)
        head = (f'/* The seed of the Nox compiler for {target}: compiler/nox.nox as C,\n'
                f' * written by `python bootstrap/build.py --seeds` (see bootstrap/README.md).\n'
                f' * Build: cc {flags}\n'
                f' */\n')
        path = os.path.join(SEEDS, f'{target}.c')
        with open(path, 'w', encoding='utf-8', newline='\n') as f:
            f.write(head + code)
        say(f'wrote {os.path.relpath(path, ROOT)} ({len(code) // 1024} KiB)')
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description='Builds the Nox compiler into bin/nox.')
    ap.add_argument('--from', dest='how', choices=['seed', 'python'],
                    help='start again from the C seed or the Python compiler (default: bin/nox if there is one)')
    ap.add_argument('--seeds', nargs='*', metavar='TARGET',
                    help=f'write the C seeds (bootstrap/seed/) with bin/nox (default: {" ".join(SEED_TARGETS)})')
    args = ap.parse_args()
    if args.seeds is not None:
        return write_seeds(args.seeds or SEED_TARGETS)
    ok = build(args.how or 'auto')
    if ok:
        say(f'{os.path.relpath(NOX, ROOT)} is up to date')
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
