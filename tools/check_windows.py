"""Checks the Windows side of the standard library without Windows.

Every test of tests/std/ (and each file given on the command line) is
compiled by nox for `x86_64-windows`, and the C it gives is checked by
clang for a mingw target (`-fsyntax-only`), against tools/winstub/: just
enough of the C headers' declarations for the code nox writes. That
catches Nox code that doesn't compile for Windows and C that doesn't type
check there (calling conventions, sizes); it can't run anything, so the
Windows code still needs a real Windows (or wine) to be tested.

    python tools/check_windows.py [file.nox ...]     # exit 1 on a problem
"""
from __future__ import annotations

import glob
import os
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TARGET = 'x86_64-windows'


def check(path: str, tmp: str, compiler: list[str]) -> str | None:
    """None if `path` compiles for Windows, else what went wrong."""
    env = dict(os.environ, PYTHONPATH=ROOT)
    mode = ['--test'] if '/tests/std/' in path.replace('\\', '/') else []
    r = subprocess.run([*compiler, 'c', '--target', TARGET, *mode, path],
                       capture_output=True, text=True, env=env, cwd=ROOT)
    if r.returncode:
        return r.stderr.strip() or r.stdout.strip()
    c_file = os.path.join(tmp, os.path.basename(path) + '.c')
    with open(c_file, 'w', encoding='utf-8') as f:
        f.write(r.stdout)
    resource = subprocess.run(['clang', '-print-resource-dir'], capture_output=True, text=True).stdout.strip()
    r = subprocess.run(['clang', '--target=x86_64-w64-windows-gnu', '-nostdinc',
                        '-isystem', os.path.join(ROOT, 'tools', 'winstub'),
                        '-isystem', os.path.join(resource, 'include'),
                        '-fsyntax-only', '-w', c_file], capture_output=True, text=True)
    return r.stderr.strip() if r.returncode else None


def main(files: list[str], compiler: list[str] | None = None) -> list[str]:
    """The problems found (each a message), checking `files` or tests/std/
    with `compiler` (a command; default: bin/nox, see bootstrap/build.py)."""
    if not compiler:
        sys.path.insert(0, os.path.join(ROOT, 'bootstrap'))
        import build
        if not build.build():
            return ['bin/nox could not be built']
        compiler = [build.NOX]
    if shutil.which('clang') is None:
        return []                                # nothing to check with
    files = files or sorted(glob.glob(os.path.join(ROOT, 'tests', 'std', '*.nox')))
    problems = []
    with tempfile.TemporaryDirectory() as tmp:
        for path in files:
            err = check(os.path.abspath(path), tmp, compiler)
            if err:
                problems.append(f'{os.path.relpath(path, ROOT)}:\n{err}')
    return problems


if __name__ == '__main__':
    found = main(sys.argv[1:])
    print('\n\n'.join(found) if found else 'ok')
    sys.exit(1 if found else 0)
