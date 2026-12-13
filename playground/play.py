"""The Nox playground loop: run a program again every time you save it.

    python playground/play.py                     watch playground/scratch/main.nox (created if missing)
    python playground/play.py FILE                watch FILE
    python playground/play.py --new NAME          start playground/scratch/NAME.nox from the template
    python playground/play.py --new NAME --from shapes
                                                  ... from playground/starters/shapes.nox
    python playground/play.py FILE --test         run its `test...` procedures instead of `main`
    python playground/play.py FILE --c            show the generated C instead of running
    python playground/play.py FILE --once         run once and exit (no watching)
    python playground/play.py FILE -- -O fast     pass options on to nox

A run is triggered by any change to FILE, to another .nox file next to it,
or to the standard library. Stop with Ctrl+C.
"""
from __future__ import annotations

import argparse
import glob
import os
import shutil
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SCRATCH = os.path.join(HERE, 'scratch')
STARTERS = os.path.join(HERE, 'starters')

TEMPLATE = """std := import("std.nox");
using std.prelude;

main := proc() {
    println("hello from the playground"&);
};
"""


def new_file(name: str, starter: str | None) -> str:
    os.makedirs(SCRATCH, exist_ok=True)
    path = os.path.join(SCRATCH, name if name.endswith('.nox') else name + '.nox')
    if os.path.exists(path):
        sys.exit(f'{os.path.relpath(path)} already exists')
    if starter:
        source = os.path.join(STARTERS, starter if starter.endswith('.nox') else starter + '.nox')
        if not os.path.exists(source):
            names = sorted(os.path.splitext(os.path.basename(p))[0]
                           for p in glob.glob(os.path.join(STARTERS, '*.nox')))
            sys.exit(f'no starter named {starter!r}; there are: {", ".join(names)}')
        shutil.copyfile(source, path)
    else:
        with open(path, 'w', encoding='utf-8') as f:
            f.write(TEMPLATE)
    print(f'created {os.path.relpath(path)}')
    return path


def watched(path: str) -> dict[str, float]:
    """Modification times of everything a run depends on."""
    files = glob.glob(os.path.join(os.path.dirname(path), '*.nox'))
    files += glob.glob(os.path.join(ROOT, 'lib', '**', '*.nox'), recursive=True)
    times = {}
    for f in files + [path]:
        try:
            times[f] = os.path.getmtime(f)
        except OSError:
            pass
    return times


def run(path: str, action: str, extra: list[str]) -> None:
    sys.path.insert(0, os.path.join(ROOT, 'bootstrap'))
    import build                      # bin/nox, built first if compiler/ or lib/ changed
    if not build.build():
        return
    command = [build.NOX, action, path, *extra]
    print(f'\x1b[2J\x1b[H\x1b[2m$ nox {action} {os.path.relpath(path)} {" ".join(extra)}\x1b[0m',
          flush=True)
    start = time.monotonic()
    result = subprocess.run(command, cwd=ROOT)
    seconds = time.monotonic() - start
    status = 'ok' if result.returncode == 0 else f'exit {result.returncode}'
    print(f'\x1b[2m--- {status} in {seconds:.2f}s; waiting for changes (Ctrl+C to stop)\x1b[0m',
          flush=True)


def main() -> None:
    argv = sys.argv[1:]
    extra = []
    if '--' in argv:
        extra = argv[argv.index('--') + 1:]
        argv = argv[:argv.index('--')]
    parser = argparse.ArgumentParser(description='Run a Nox program again on every save.')
    parser.add_argument('file', nargs='?')
    parser.add_argument('--new', metavar='NAME', help='start a new file in playground/scratch')
    parser.add_argument('--from', dest='starter', metavar='STARTER',
                        help='with --new: copy this starter instead of the template')
    parser.add_argument('--test', action='store_true', help='run the test procedures')
    parser.add_argument('--c', action='store_true', help='show the generated C')
    parser.add_argument('--once', action='store_true', help='run once, then exit')
    args = parser.parse_args(argv)

    if args.new:
        path = new_file(args.new, args.starter)
    elif args.file:
        path = os.path.abspath(args.file)
    else:
        path = os.path.join(SCRATCH, 'main.nox')
        if not os.path.exists(path):
            new_file('main', None)
    if not os.path.exists(path):
        sys.exit(f'{args.file}: no such file')

    action = 'c' if args.c else 'test' if args.test else 'run'
    if args.once:
        run(path, action, extra)
        return
    seen = watched(path)
    run(path, action, extra)
    try:
        while True:
            time.sleep(0.3)
            now = watched(path)
            if now != seen:
                seen = now
                run(path, action, extra)
    except KeyboardInterrupt:
        print()


if __name__ == '__main__':
    main()
