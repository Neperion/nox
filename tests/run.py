"""Nox test runner.

    python tests/run.py            run everything
    python tests/run.py tour       only cases whose name contains "tour"
    python tests/run.py --compiler "./nox"   the same suite against another compiler
    python tests/run.py --timeout 60 std     a case still running after 60 s fails
    python tests/run.py --backend native     programs for this computer through the native code generator
                                             (default: --backend c, whatever the compiler's own default)

Without a C compiler on the PATH (gcc, cc, clang), programs are built with
the native code generator (`--backend native` unless given), and a case that
fails only for want of one (its messages say "no C compiler") is skipped.

Names use `/` on every system (`tests/std/thread`), and so may the filter.

The compiler tested is bin/nox, the Nox compiler built from compiler/nox.nox;
it is built first when compiler/ or lib/ changed since it was (by itself,
else from the C seed or the Python compiler: bootstrap/build.py).
`--compiler CMD` runs every case through CMD instead (split like a shell
command), which must take the same commands: `check`, `c`, `run`, `test`,
`audit`, `stack`, `fmt --check FILE...`, and `-O MODE`, `--test`,
`--target`.

Cases:
  * every ```nox block of docs/learn/*.md and docs/book/*.md (an
    ```output block right after it must match what the program prints; a
    block right after a `<!-- fragment -->` line is not run; a line that
    starts with `# ` is one the website hides, and counts without the mark);
  * every program in examples/, playground/starters/ and tests/lang/ (an `X.out` file next to
    `X.nox` must match its output; `test...` procedures must pass; files
    without `main` or tests only need to type-check; `// link: x.c y.s` at
    the top builds and links C and assembly files given next to the program);
  * tests/errors/X.nox must fail to compile with the message on its first
    line `// error: MSG` in the first line of the first error (the rest of
    the message, and later errors, may be worded freely), and with each
    `// note: TEXT` that follows (`// target: T` checks it for that
    target: a processor's register names);
  * tests/warnings/X.nox must compile with the warning `// warning: MSG`,
    and nothing else may warn;
  * tests/panics/X.nox must panic at runtime with `// panic: MSG`;
  * tests/audit/X.nox: `nox audit` must print exactly X.audit;
  * tests/freestanding/X.nox: built for a Cortex-M3 without an OS
    (`--target arm-freestanding`, the linker script and semihost.c next to
    them), in debug and small mode (or the `// mode:` one), and run on QEMU's mps2-an385 board:
    exit 0, or the `// exit:` and `// stderr:` tags (`// linker: generated`:
    without `-T`, the script written from the chip's memory); skipped without clang
    and qemu-system-arm (a file without `main`, the chip package they
    import, is only checked);
  * tests/wasm/X.nox: built for WebAssembly without WASI
    (`--target wasm32-freestanding`), in debug and small mode (or the
    `// mode:` one), and run under node through lib/js/nox.js: the output
    must match X.out, with exit 0 or the `// exit:` and `// stderr:` tags;
    with X.mjs next to it, node runs that script on the module instead
    (it loads the program as a page would) and it must exit 0; with
    `// error:`, the build must fail with that text; skipped without node
    or Clang's wasm32 support;
  * tests/debug/X.nox: built with `--backend native` in debug mode and
    run under gdb with the commands of X.gdb: each line of X.out must
    come in gdb's output, in order (paths from the checkout, addresses
    as ADDR); skipped without gdb or off x86-64 Linux;
  * tests/lib/X.nox: built as a shared library (`--shared`) and as a
    static one (`--lib`), in debug mode (or the `// mode:` one), each
    linked with the C program X.c next to it, which must print X.out;
    skipped off Linux;
  * tests/stack/X.nox: `nox stack` (with the options of `// stack: ...`,
    and the C library linked: NOX_LIBC=1) must print X.stack, with every
    byte count as N and the list of C functions as `(...)` (they depend
    on gcc and the system), and exit 1 when it says "over the limit";
    skipped when the C compiler isn't gcc;
    with `--backend native`, X.native.stack when there is one (the
    machine code calls its own runtime procedures);
  * `// mode: fast` among a file's first comment lines builds it in
    that mode; `// exit: N` expects that exit code, and each `// stderr: TEXT`
    that text in its error output; each `// also: ARGS` runs the file's
    tests once more with those arguments (`--cflag -DNOX_SOFT_128`);
  * the editor files in editors/ must match the grammar (tools/editors.py),
    and so must compiler/grammar.nox (tools/gen_grammar.py),
    lib/builtin/ryu_tables.nox (tools/gen_ryu.py), the cases of
    tests/lang/wide_integers.nox (tools/gen_wide_test.py) and the chip package
    tests/freestanding/mps2_an385.nox (tools/svd2nox.py);
  * lib/, compiler/, examples/, playground/starters/ and tests/ must be in the standard
    format (`nox fmt --check`);
  * the language server, `nox lsp`, must answer as tests/ide/check.py
    expects;
  * tests/std/ must compile for Windows, its C checked by clang
    (tools/check_windows.py; skipped without clang);
  * examples/, tests/lang/ and tests/std/ must pass built for wasm32-wasi
    and run by wasmtime, as on the machine itself, except a file whose
    `// needs: ...` names what WASI lacks (threads, processes, sockets,
    fibers, call_stack) or a file with `// link:` (skipped without wasmtime, or without
    a C compiler and C library for wasm32-wasi);
  * every file of lib/ and compiler/ must check without errors, every procedure in it
    compiled whether something calls it or not (programs only check their
    own files that way);
  * examples/gpu/compute.nox must run its compute shader on the GPU
    through WebGPU's C header, when NOX_WGPU names an unpacked release of
    wgpu-native (its include/ and lib/), and the machine has a GPU or
    Mesa's lavapipe (skipped without NOX_WGPU).
"""
from __future__ import annotations

import argparse
import glob
import os
import re
import shlex
import subprocess
import sys
import shutil
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from grammar import PANIC_EXIT_CODE  # noqa: E402

HAS_TESTS = re.compile(r'^\s*test\w*\s*:=\s*proc', re.M)
HAS_MAIN = re.compile(r'^main\s*:=', re.M)


COMPILER: list[str] = []                # the command that compiles: bin/nox, or --compiler
TIMEOUT = 300                           # seconds a compiler command may take (--timeout)
BACKEND = 'c'                           # --backend: given to build, run, test and stack for the host target
NO_CC = False                           # no C compiler on the PATH: the cases that need one are skipped


def compiler_command(text: str) -> list[str]:
    """`--compiler CMD` as a list; a relative program path is made absolute,
    since cases run from the repository's root."""
    cmd = shlex.split(text, posix=os.name != 'nt')
    if cmd and (os.sep in cmd[0] or '/' in cmd[0]):
        cmd[0] = os.path.abspath(cmd[0])
    return cmd


def kill_tree(p: subprocess.Popen):
    """Stops a command and what it started (the program `run` and `test` build)."""
    if os.name == 'nt':
        subprocess.run(['taskkill', '/F', '/T', '/PID', str(p.pid)], capture_output=True)
    else:
        import signal
        try:
            os.killpg(p.pid, signal.SIGKILL)
        except OSError:
            p.kill()


def nox(*args, stdin: str | None = None, env: dict | None = None):
    if BACKEND and args and args[0] in ('build', 'run', 'test', 'stack') and '--target' not in args and '--backend' not in args:
        args = (args[0], '--backend', BACKEND, *args[1:])
    # Programs read an empty standard input, never the terminal's.
    p = subprocess.Popen([*COMPILER, *args], cwd=ROOT, text=True, encoding='utf-8',
                         env={**os.environ, **env} if env else None,
                         stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                         stdin=subprocess.PIPE if stdin is not None else subprocess.DEVNULL,
                         start_new_session=os.name != 'nt')
    try:
        out, err = p.communicate(stdin, timeout=TIMEOUT)
    except subprocess.TimeoutExpired:
        kill_tree(p)
        out, err = p.communicate()
        err += f'\ntimed out after {TIMEOUT} s: nox {" ".join(args)}\n'
        return subprocess.CompletedProcess(p.args, -1, out, err)
    return subprocess.CompletedProcess(p.args, p.returncode, out, err)


def first_error(stderr: str) -> str | None:
    """The first line of the first error a compiler printed (the message
    after `error: `), or None."""
    for line in stderr.splitlines():
        m = re.search(r'\berror: (.*)', line)
        if m:
            return m.group(1)
    return None


def first_line_tag(src: str, key: str) -> str | None:
    """`// key: value` among the comment lines that open the file."""
    for line in src.splitlines():
        if not line.startswith('//'):
            break
        m = re.match(rf'//\s*{key}:\s*(.*)', line)
        if m:
            return m.group(1).strip()
    return None


def header_tags(src: str, key: str) -> list[str]:
    """Every `// key: value` among the comment lines that open the file."""
    out = []
    for line in src.splitlines():
        if not line.startswith('//'):
            break
        m = re.match(rf'//\s*{key}:\s*(.*)', line)
        if m:
            out.append(m.group(1).strip())
    return out


def mode_args(src: str) -> list[str]:
    """`// mode: fast` at the top: build in that mode."""
    mode = first_line_tag(src, 'mode')
    return ['-O', mode] if mode else []


def check_program(path: str, src: str, want_output: str | None, target: list[str] = []) -> list[str]:
    """Runs one program the way its content asks for; returns failure messages.
    `target`: `['--target', T]` to build it for another target (and run it
    through that target's runner)."""
    fails = []
    # `// link: a.c b.s` at the top: C and assembly files built and linked in (next to the program)
    asm = [os.path.join(os.path.dirname(path), f) for f in (first_line_tag(src, 'link') or '').split()]
    if HAS_TESTS.search(src):
        r = nox('test', path, *asm, *mode_args(src), *target)
        if r.returncode != 0:
            fails.append(r.stdout + r.stderr)
        elif 'warning:' in r.stderr:
            fails.append('unexpected warning:\n' + r.stderr)
        # `// also: ARGS` at the top: the tests run again with those arguments
        for extra in header_tags(src, 'also'):
            more = extra.split()
            if BACKEND != 'c' and any(a.startswith(('--fuzz', '--coverage')) for a in more):
                if NO_CC:
                    continue
                more = ['--backend', 'c', *more]        # (they instrument the C)
            r = nox('test', path, *asm, *mode_args(src), *more)
            if r.returncode != 0:
                fails.append(f'with {extra}:\n{r.stdout}{r.stderr}')
    if HAS_MAIN.search(src):
        r = nox('run', path, *asm, *mode_args(src), *target)
        want_exit = int(first_line_tag(src, 'exit') or 0)
        missing = [w for w in header_tags(src, 'stderr') if w not in r.stderr]
        if want_exit and (r.returncode != want_exit or missing):
            fails.append(f'expected exit {want_exit} and stderr {missing}, got exit {r.returncode}\n{r.stderr}')
        elif want_exit:
            pass
        elif r.returncode != 0:
            fails.append(f'exit {r.returncode}\n{r.stdout}{r.stderr}')
        elif want_output is not None and r.stdout != want_output:
            fails.append(f'--- expected\n{want_output}--- got\n{r.stdout}')
    elif not HAS_TESTS.search(src):
        r = nox('check', path)
        if r.returncode != 0:
            fails.append(r.stderr)
    if not fails and HAS_MAIN.search(src) and 'warning:' in r.stderr:
        fails.append('unexpected warning:\n' + r.stderr)
    return fails


def stack_shape(text: str) -> str:
    """`nox stack`'s report without what depends on gcc and the system:
    each byte count is N, the C functions it calls are `(...)`, the lines
    of the library's procedures (the native code's runtime) are N, and the
    columns are single spaces."""
    out = []
    for line in text.replace('\r\n', '\n').splitlines():
        line = re.sub(r'calls into C \(.*\):', 'calls into C (...):', line)
        line = re.sub(r'(\bstd/[^\s:]*\.nox):\d+', r'\1:N', line)
        line = re.sub(r'(?<![\w:.])\d+(?![\w.])', 'N', line)
        out.append(re.sub(r'\s+', ' ', line).strip())
    return '\n'.join(out) + '\n'


def file_cases():
    for path in sorted(glob.glob(os.path.join(ROOT, 'examples', '*.nox')) +
                       glob.glob(os.path.join(ROOT, 'playground', 'starters', '*.nox')) +
                       glob.glob(os.path.join(ROOT, 'tests', '**', '*.nox'), recursive=True)):
        if os.sep + 'ide' + os.sep in path:
            continue                      # editor fixtures, checked by tests/ide/check.py
        if os.sep + 'packages' + os.sep in path:
            continue                      # a project and its packages, built by packages_check
        yield os.path.relpath(path, ROOT), path


def run_file(rel: str, path: str) -> list[str]:
    with open(path, encoding='utf-8', errors='replace') as f:     # (one error test isn't UTF-8)
        src = f.read()
    parts = rel.replace('\\', '/').split('/')
    if 'errors' in parts:
        want = first_line_tag(src, 'error')
        target = first_line_tag(src, 'target')
        on = ['--target', target] if target else []
        r = nox('check', rel, *on)
        if r.returncode == 0:
            r = nox('c', rel, *on)
        if r.returncode == 0:
            return ['compiled, but an error was expected']
        if want and want not in (first_error(r.stderr) or ''):
            return [f'expected error {want!r} first, got:\n{r.stderr}']
        missing = [n for n in header_tags(src, 'note') if f'note: {n}' not in r.stderr]
        return [f'expected notes {missing}, got:\n{r.stderr}'] if missing else []
    if 'warnings' in parts:
        want = first_line_tag(src, 'warning')
        r = nox('check', rel)
        if r.returncode != 0:
            return [f'expected only a warning, got:\n{r.stderr}']
        return [] if want and f'warning: {want}' in r.stderr else [f'expected warning {want!r}, got:\n{r.stderr}']
    if 'audit' in parts:
        r = nox('audit', rel)
        want = open(os.path.splitext(path)[0] + '.audit', encoding='utf-8').read()
        got = r.stdout.replace('\r\n', '\n').replace(rel, rel.replace('\\', '/'))      # (Windows: `tests\audit\...`)
        if r.returncode != 0 or got != want:
            return [f'nox audit: exit {r.returncode}, expected:\n{want}got:\n{got}{r.stderr}']
        return []
    if 'freestanding' in parts:
        return run_freestanding(rel, src)
    if 'wasm' in parts:
        return run_wasm(rel, path, src)
    if 'debug' in parts:
        return run_debugger(rel, path)
    if parts[:2] == ['tests', 'lib']:
        return run_library(rel, path, src)
    if 'stack' in parts:
        options = (first_line_tag(src, 'stack') or '').split()
        # with the C library on every system (Linux builds a program that
        # uses no C without it: its own write, another chain of calls)
        r = nox('stack', rel, *options, env={'NOX_LIBC': '1'})
        if 'needs gcc' in r.stderr:
            return []                     # another C compiler: nothing to compare
        expected = os.path.splitext(path)[0] + '.stack'
        native = os.path.splitext(path)[0] + '.native.stack'    # (the native code's own runtime calls)
        if BACKEND == 'native' and '--target' not in options and os.path.exists(native):
            expected = native
        want = open(expected, encoding='utf-8').read()
        got = stack_shape(r.stdout.replace(rel, rel.replace('\\', '/')))
        want_exit = 1 if 'over the limit' in want else 0
        if r.returncode != want_exit or got != want:
            return [f'nox stack: exit {r.returncode} (expected {want_exit}), expected:\n{want}got:\n{got}{r.stderr}']
        return []
    if 'panics' in parts:
        want = first_line_tag(src, 'panic')
        r = nox('run', rel, *mode_args(src))
        if r.returncode != PANIC_EXIT_CODE:
            return [f'expected a panic, got exit {r.returncode}\n{r.stderr}']
        return [] if not want or want in r.stderr else [f'expected panic {want!r}, got:\n{r.stderr}']
    out = os.path.splitext(path)[0] + '.out'
    want = open(out, encoding='utf-8').read() if os.path.exists(out) else None
    return check_program(rel, src, want)


def run_freestanding(rel: str, src: str) -> list[str]:
    """Builds a program of tests/freestanding/ for a Cortex-M3 without an OS
    and runs it on QEMU (semihosting: semihost.c). With `// error: text`,
    the build must fail with that text instead."""
    import shutil
    if not HAS_MAIN.search(src):
        r = nox('check', rel)               # a module the programs import (a chip package)
        return [r.stderr] if r.returncode else []
    qemu = shutil.which('qemu-system-arm')
    if not qemu or not shutil.which('clang'):
        return []                         # no toolchain or emulator here: nothing to run
    here = os.path.join('tests', 'freestanding')
    want_exit = int(first_line_tag(src, 'exit') or 0)
    fails = []
    with tempfile.TemporaryDirectory() as tmp:
        for mode in [first_line_tag(src, 'mode')] if first_line_tag(src, 'mode') else ['debug', 'small']:
            elf = os.path.join(tmp, f'{mode}.elf')
            # `// linker: generated`: the script the build writes from the chip's memory
            script = [] if first_line_tag(src, 'linker') == 'generated' else ['-T', os.path.join(here, 'mps2-an385.ld')]
            r = nox('build', rel, os.path.join(here, 'semihost.c'), '--target', 'arm-freestanding',
                    '--cpu', 'cortex-m3', *script, '-O', mode, '-o', elf)
            want_error = first_line_tag(src, 'error')
            if want_error:
                if r.returncode == 0 or want_error not in r.stderr:
                    fails.append(f'{mode}: expected the build to fail with {want_error!r}, got:\n{r.stderr}')
                continue
            if r.returncode != 0:
                fails.append(f'{mode}: build failed:\n{r.stderr}')
                continue
            try:
                ran = subprocess.run([qemu, '-M', 'mps2-an385', '-nographic', '-monitor', 'none',
                                      '-semihosting-config', 'enable=on,target=native', '-kernel', elf],
                                     capture_output=True, text=True, timeout=30)
            except subprocess.TimeoutExpired:
                fails.append(f'{mode}: still running on QEMU after 30 s')
                continue
            output = ran.stdout + ran.stderr
            missing = [w for w in header_tags(src, 'stderr') if w not in output]
            if ran.returncode != want_exit or missing:
                fails.append(f'{mode}: expected exit {want_exit} and output {missing}, got exit {ran.returncode}:\n{output}')
    return fails


def run_debugger(rel: str, path: str) -> list[str]:
    """Builds a program of tests/debug/ with the native code generator in
    debug mode and runs it under gdb with the commands of X.gdb (the
    pretty printers of lib/gdb/nox-gdb.py loaded): each line of X.out must
    come in its output, in that order, once the checkout's path is cut from
    the paths and each address is ADDR. Skipped without gdb, or where the
    native code generator makes no code (not x86-64 Linux)."""
    import platform
    import shutil
    gdb = shutil.which('gdb')
    if not gdb or sys.platform != 'linux' or platform.machine() not in ('x86_64', 'AMD64'):
        return []
    base = os.path.splitext(path)[0]
    with tempfile.TemporaryDirectory() as tmp:
        exe = os.path.join(tmp, 'program')
        r = nox('build', rel, '--backend', 'native', '-O', 'debug', '-o', exe)
        if r.returncode != 0:
            return [f'build failed:\n{r.stderr}']
        p = subprocess.run([gdb, '-batch', '-nx', '-iex', f'add-auto-load-safe-path {os.path.join(ROOT, "lib", "gdb")}',
                            '-x', base + '.gdb', exe], cwd=ROOT, text=True, encoding='utf-8', errors='replace',
                           stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=TIMEOUT)
    got = []
    for line in p.stdout.splitlines():
        line = line.replace(ROOT + os.sep, '').replace(ROOT + '/', '')
        got.append(re.sub(r'0x[0-9a-f]+', 'ADDR', line).rstrip())
    want = open(base + '.out', encoding='utf-8').read().splitlines()
    k = 0
    for line in got:
        if k < len(want) and line == want[k]:
            k += 1
    if k < len(want):
        return [f'gdb: expected the line\n{want[k]}\n(and the ones after it, in order) in:\n' + '\n'.join(got)]
    return []


def run_library(rel: str, path: str, src: str) -> list[str]:
    """Builds a library of tests/lib/ as a shared library (`--shared`) and
    as a static one (`--lib`), in debug mode (or the `// mode:` one), links
    each with the C program X.c next to it, and runs that: it must print
    X.out and exit 0. Skipped off Linux, where libraries are named and found
    other ways."""
    import shutil
    cc = shutil.which('cc') or shutil.which('gcc') or shutil.which('clang')
    if sys.platform != 'linux' or not cc:
        return []
    base = os.path.splitext(path)[0]
    mode = first_line_tag(src, 'mode') or 'debug'
    want = open(base + '.out', encoding='utf-8').read()
    fails = []
    with tempfile.TemporaryDirectory() as tmp:
        for flag, name, link in (('--shared', 'libtest.so', []), ('--lib', 'libtest.a', ['-lm', '-lpthread'])):
            lib = os.path.join(tmp, name)
            r = nox('build', rel, flag, '-O', mode, '-o', lib)
            if r.returncode != 0:
                fails.append(f'{flag}: build failed:\n{r.stderr}')
                continue
            exe = os.path.join(tmp, 'program')
            c = subprocess.run([cc, base + '.c', lib, *link, '-o', exe], capture_output=True, text=True)
            if c.returncode != 0:
                fails.append(f'{flag}: linking {os.path.basename(base)}.c failed:\n{c.stderr}')
                continue
            p = subprocess.run([exe], capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=TIMEOUT)
            if p.returncode != 0 or p.stdout != want:
                fails.append(f'{flag}: exit {p.returncode}, expected:\n{want}got:\n{p.stdout}{p.stderr}')
    return fails


def run_wasm(rel: str, path: str, src: str) -> list[str]:
    """Builds a program of tests/wasm/ for WebAssembly without WASI
    (`--target wasm32-freestanding`), in debug and small mode (or the
    `// mode:` one), and runs it under node through lib/js/nox.js: its
    output must match X.out, with exit 0 or the `// exit:` code and each
    `// stderr:` text in what it printed. With X.mjs next to it, node runs
    that script on the built module instead (it loads the program as a page
    would), which must exit 0; with `// glue: NAME.js`, the build also
    writes its JavaScript glue (`--js`) as NAME.js beside nox.js, and the
    script gets that path second. With `// error: text`, the build must fail
    with that text. Skipped without node or Clang's wasm32 support (its
    compiler-rt included: libclang-rt-N-dev-wasm32 on Ubuntu)."""
    import shutil
    node = shutil.which('node')
    if not node:
        return []
    want_error = first_line_tag(src, 'error')
    base = os.path.splitext(path)[0]
    want_exit = int(first_line_tag(src, 'exit') or 0)
    fails = []
    with tempfile.TemporaryDirectory() as tmp:
        for mode in [first_line_tag(src, 'mode')] if first_line_tag(src, 'mode') else ['debug', 'small']:
            wasm = os.path.join(tmp, f'{mode}.wasm')
            glue = first_line_tag(src, 'glue')
            extra = ['--js', os.path.join(tmp, glue)] if glue else []
            if glue:
                shutil.copy(os.path.join(ROOT, 'lib', 'js', 'nox.js'), os.path.join(tmp, 'nox.js'))
            r = nox('build', rel, '--target', 'wasm32-freestanding', '-O', mode, '-o', wasm, *extra)
            if r.returncode != 0 and 'no C compiler for wasm32' in r.stderr:
                return []                 # no Clang here at all
            if want_error:
                if r.returncode == 0 or want_error not in r.stderr:
                    fails.append(f'{mode}: expected the build to fail with {want_error!r}, got:\n{r.stderr}')
                continue
            if r.returncode != 0:
                if ('unknown target triple' in r.stderr or 'wasm-ld' in r.stderr and 'not found' in r.stderr
                        or 'libclang_rt.builtins-wasm32.a' in r.stderr):
                    return []             # no Clang for wasm32 here, or without its compiler-rt
                fails.append(f'{mode}: build failed:\n{r.stderr}')
                continue
            script = base + '.mjs'
            if os.path.exists(script):
                ran = subprocess.run([node, script, wasm, *([os.path.join(tmp, glue)] if glue else [])],
                                     capture_output=True, text=True, timeout=60)
                if ran.returncode != 0:
                    fails.append(f'{mode}: {os.path.basename(script)} failed (exit {ran.returncode}):\n{ran.stdout}{ran.stderr}')
                continue
            ran = subprocess.run([node, os.path.join(ROOT, 'lib', 'js', 'nox.js'), wasm],
                                 capture_output=True, text=True, timeout=60)
            output = ran.stdout + ran.stderr
            missing = [w for w in header_tags(src, 'stderr') if w not in output]
            if ran.returncode != want_exit or missing:
                fails.append(f'{mode}: expected exit {want_exit} and output {missing}, got exit {ran.returncode}:\n{output}')
                continue
            out = base + '.out'
            if os.path.exists(out):
                want = open(out, encoding='utf-8').read()
                if ran.stdout != want:
                    fails.append(f'{mode}: expected output:\n{want}got:\n{ran.stdout}')
    return fails


def doc_cases():
    """(name, source, expected output) for every ```nox block of the
    learning pages. (The blogs are on the website, noxlang.dev, whose build
    runs theirs.) A line the website hides (as in Rust's
    books) starts with `# `; the program has it without the mark."""
    paths = sorted(glob.glob(os.path.join(ROOT, 'docs', 'learn', '*.md')) +
                   glob.glob(os.path.join(ROOT, 'docs', 'book', '*.md')))
    for path in paths:
        rel = os.path.relpath(path, ROOT).replace(os.sep, '/')
        text = open(path, encoding='utf-8').read()
        blocks = list(re.finditer(r'^```(nox|output)\n(.*?)^```', text, re.S | re.M))
        for i, b in enumerate(blocks):
            if b.group(1) != 'nox' or text[:b.start()].rstrip().endswith('<!-- fragment -->'):
                continue
            line = text.count('\n', 0, b.start()) + 1
            nxt = blocks[i + 1] if i + 1 < len(blocks) else None
            want = nxt.group(2) if nxt and nxt.group(1) == 'output' else None
            # lines the website hides start with `# ` (or are a lone `#`)
            src = re.sub(r'(?m)^#$', '', re.sub(r'(?m)^# ', '', b.group(2)))
            yield f'{rel}:{line}', src, want


def format_check() -> list[str]:
    """Every source in the repo is in the standard format (`fmt --check`;
    a file the formatter leaves as it is is also stable under it)."""
    paths = []
    for d in ('lib', 'lib/builtin', 'lib/std', 'lib/std/io', 'lib/std/math', 'lib/std/os', 'lib/std/start', 'lib/std/stream', 'lib/std/http', 'lib/std/term', 'lib/std/testing', 'lib/std/time', 'lib/std/unicode', 'compiler', 'examples', 'examples/gpu', 'playground/starters', 'tests/std',
              'tests/lang', 'tests/lang/modules', 'tests/panics', 'tests/warnings', 'tests/compiler', 'tests/audit', 'tests/stack',
              'tests/wasm', 'tests/debug', 'tests/lib', 'tests/testing'):
        paths += sorted(os.path.relpath(p, ROOT) for p in glob.glob(os.path.join(ROOT, d, '*.nox')))
    r = nox('fmt', '--check', *paths)
    fails = [l for l in (r.stdout + r.stderr).splitlines() if l.strip()]
    if r.returncode and not fails:
        fails.append(f'fmt --check: exit {r.returncode}')
    return [f'{l} (run `bin/nox fmt {l.split(":")[0]}`)' if l.endswith(': not formatted') else l for l in fails]


def library_check() -> list[str]:
    """Every procedure of the library compiles, called or not (`check` on a
    file compiles all of its procedures)."""
    fails = []
    for d in ('lib', 'lib/builtin', 'lib/std', 'lib/std/io', 'lib/std/os', 'lib/std/stream', 'lib/std/crypto', 'lib/std/http', 'lib/std/term', 'lib/std/testing', 'lib/std/time', 'compiler'):
        for path in sorted(glob.glob(os.path.join(ROOT, d, '*.nox'))):
            r = nox('check', os.path.relpath(path, ROOT))
            if r.returncode:
                fails.append(r.stderr.strip() or f'{os.path.relpath(path, ROOT)}: exit {r.returncode}')
    return fails


def gpu_check() -> list[str]:
    """examples/gpu/compute.nox through wgpu-native (NOX_WGPU: an unpacked
    release, with include/ and lib/): its last line is the shader's result."""
    root = os.environ.get('NOX_WGPU')
    if not root:
        return []
    lib = os.path.join(root, 'lib')
    flags = ['--cflag', '-I' + os.path.join(root, 'include'), '-l', 'wgpu_native', '--cflag', '-L' + lib]
    if os.name != 'nt':
        flags += ['--cflag', '-Wl,-rpath,' + lib]       # (Windows finds the DLL on PATH)
    r = nox('run', 'examples/gpu/compute.nox', *flags)
    lines = r.stdout.splitlines()
    if r.returncode != 0 or not lines or lines[-1] != '1.0 3.0 1999.0':
        return [f'exit {r.returncode}\n{r.stdout}{r.stderr}']
    return []


# What a target can't do, by the words of `// needs: ...` at the top of a
# file (a file needing one of them is skipped there). WASI preview 1 has no
# threads, processes, sockets or stack switching, and WebAssembly no call
# stack a program can walk (`builtin.call_stack` finds nothing).
TARGET_LACKS = {
    'wasm32-wasi': {'threads', 'processes', 'sockets', 'fibers', 'call_stack', 'x86_64'},
}


def target_check(target: str, runner: str) -> list[str]:
    """The programs and tests of examples/, tests/lang/ and tests/std/ built
    for `target` and run through `runner` (`wasmtime`), as on the machine
    itself; a file whose `// needs:` the target lacks is skipped. Nothing
    runs without the runner or a C compiler and C library for the target."""
    import shutil
    if not shutil.which(runner):
        return []
    probe = nox('build', 'examples/hello.nox', '--target', target, '-o', os.path.join(tempfile.gettempdir(), f'nox-probe-{target}'))
    if probe.returncode != 0:
        return []                         # no C compiler or C library for it here
    fails = []
    lacks = TARGET_LACKS.get(target, set())
    for d in ('examples', 'tests/lang', 'tests/std'):
        for path in sorted(glob.glob(os.path.join(ROOT, d, '*.nox'))):
            rel = os.path.relpath(path, ROOT)
            with open(path, encoding='utf-8') as f:
                src = f.read()
            needs = set(' '.join(header_tags(src, 'needs')).replace(',', ' ').split())
            if needs & lacks or first_line_tag(src, 'link'):
                continue
            out = os.path.splitext(path)[0] + '.out'
            want = open(out, encoding='utf-8').read() if os.path.exists(out) else None
            got = check_program(rel, src, want, ['--target', target])
            fails += [f'{rel.replace(os.sep, "/")} ({target}):\n{m}' for m in got]
    return fails


def tool_check(script: str) -> list[str]:
    """`python tools/SCRIPT --check`: its output when it fails."""
    r = subprocess.run([sys.executable, os.path.join(ROOT, 'tools', script), '--check'],
                       capture_output=True, text=True)
    return [r.stdout + r.stderr] if r.returncode else []


def lsp_check() -> list[str]:
    import importlib.util
    spec = importlib.util.spec_from_file_location('ide_check', os.path.join(ROOT, 'tests', 'ide', 'check.py'))
    ide_check = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(ide_check)
    return ide_check.main(COMPILER)


def size_check() -> list[str]:
    """`nox size` reads the program's ELF file (not on Windows: PE) and
    names the biggest parts by their Nox names."""
    if sys.platform == 'win32':
        return []
    r = nox('size', 'examples/hello.nox', '-O', 'small')
    out = r.stdout
    if r.returncode != 0 or not out.startswith('examples/hello.nox: code and constants ') or 'write_integer  builtin/format.nox:' not in out:
        return [f'nox size examples/hello.nox: exit {r.returncode}\n{out}{r.stderr}']
    return []


def testing_tools_check() -> list[str]:
    """`nox test --fuzz` finds the bug planted in tests/testing/fuzz_planted.nox
    (in a copy, so the input it keeps stays out of the repository) and `nox
    test` fails on it after; `--coverage` names the lines never run of
    tests/testing/coverage.nox and writes LCOV; `--bench` reports a time."""
    if NO_CC:
        return []
    fails = []
    with tempfile.TemporaryDirectory() as tmp:
        planted = os.path.join(tmp, 'planted.nox')
        shutil.copy(os.path.join(ROOT, 'tests', 'testing', 'fuzz_planted.nox'), planted)
        r = nox('test', planted, '--backend', 'c', '--fuzz=120s')     # (C only, also when the suite builds machine code)
        kept = glob.glob(os.path.join(tmp, 'testdata', 'fuzz', 'test_read_record', '*'))
        if r.returncode == 0 or 'fuzz: the input that failed is' not in r.stderr or not kept:
            fails.append(f'nox test --fuzz: exit {r.returncode}, kept {kept}\n{r.stdout}{r.stderr}')
        elif nox('test', planted).returncode == 0:
            fails.append('nox test passed on the input --fuzz kept')
        lcov = os.path.join(tmp, 'c.lcov')
        r = nox('test', 'tests/testing/coverage.nox', '--backend', 'c', f'--coverage={lcov}')
        text = open(lcov, encoding='utf-8').read() if os.path.exists(lcov) else ''
        if r.returncode != 0 or 'never run: 9, 15' not in r.stdout or 'DA:9,0' not in text or 'DA:21,1' not in text:
            fails.append(f'nox test --coverage: exit {r.returncode}\n{r.stdout}{r.stderr}{text}')
    r = nox('test', 'tests/testing/bench.nox', '--bench=1s')
    if r.returncode != 0 or not re.search(r'bench count: [0-9.]+ [nµm]?s per run', r.stderr):
        fails.append(f'nox test --bench: exit {r.returncode}\n{r.stdout}{r.stderr}')
    return fails


def windows_check() -> list[str]:
    sys.path.insert(0, os.path.join(ROOT, 'tools'))
    import check_windows
    return check_windows.main([], COMPILER)


def translate_c_check() -> list[str]:
    """`nox translate-c` on each C program of tests/translate_c/: the Nox
    it writes builds (with the functions left in C) and prints expected.out,
    as the C program does. Skipped off Linux or without a C compiler."""
    import shutil
    cc = shutil.which('cc') or shutil.which('gcc') or shutil.which('clang')
    if sys.platform != 'linux' or not cc:
        return []
    top = os.path.join(ROOT, 'tests', 'translate_c')
    fails = []
    for name in sorted(os.listdir(top)):
        d = os.path.join(top, name)
        if not os.path.isdir(d):
            continue
        cs = sorted(os.path.join(d, f) for f in os.listdir(d) if f.endswith('.c'))
        want = open(os.path.join(d, 'expected.out'), encoding='utf-8').read()
        with tempfile.TemporaryDirectory() as tmp:
            out = os.path.join(tmp, 'out')
            r = nox('translate-c', '-o', out, *cs)
            if r.returncode != 0:
                fails.append(f'{name}: translate-c failed:\n{r.stdout}{r.stderr}')
                continue
            left = sorted(os.path.join(out, f) for f in os.listdir(out) if f.endswith('_c.c'))
            exe = os.path.join(tmp, 'program')
            r = nox('build', os.path.join(out, 'root.nox'), *left, '--cflag', '-I' + d, '-o', exe)
            if r.returncode != 0:
                fails.append(f'{name}: build failed:\n{r.stderr}')
                continue
            p = subprocess.run([exe], capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=TIMEOUT)
            if p.returncode != 0 or p.stdout != want:
                fails.append(f'{name}: exit {p.returncode}, expected:\n{want}got:\n{p.stdout}{p.stderr}')
    return fails


def term_check() -> list[str]:
    """examples/term_events.nox in a pseudo-terminal (Linux): raw mode, keys,
    a lone Escape, the mouse, pasted text, a new size and a timeout, the
    terminal given back at the end, waiting through a blocking Stream and
    through `stream.Evented` (io_uring and poll)."""
    if not sys.platform.startswith('linux') or NO_CC:
        return []
    import pty, select, fcntl, termios, struct, signal, time
    fails = []
    with tempfile.TemporaryDirectory() as tmp:
        exe = os.path.join(tmp, 'term_events')
        r = nox('build', 'examples/term_events.nox', '-o', exe)
        if r.returncode != 0:
            return [r.stderr]
        for how in ([], ['evented'], ['poll']):
            pid, fd = pty.fork()
            if pid == 0:
                os.execv(exe, [exe] + how)
            fcntl.ioctl(fd, termios.TIOCSWINSZ, struct.pack('HHHH', 30, 100, 0, 0))
            out = b''

            def read(seconds: float) -> None:
                nonlocal out
                end = time.time() + seconds
                while time.time() < end:
                    if select.select([fd], [], [], 0.05)[0]:
                        try:
                            out += os.read(fd, 4096)
                        except OSError:
                            return
            read(0.5)
            for keys in (b'a', b'\x1b[1;5C', b'\x1b', b'\xc3\xa9', b'\x1b[200~two\r\nlines\x1b[201~', b'\x1b[<0;10;5M', b'\x03'):
                os.write(fd, keys)
                read(0.2)
            fcntl.ioctl(fd, termios.TIOCSWINSZ, struct.pack('HHHH', 40, 120, 0, 0))
            os.kill(pid, signal.SIGWINCH)
            read(2.6)
            os.write(fd, b'q')
            read(0.5)
            _, status = os.waitpid(pid, 0)
            text = out.decode('utf-8', 'replace')
            want = ['100x30', '.char(97)', '.right', '.ctrl = true', '.escape', '.char(233)', '.paste("two\\x0d\\nlines")',
                    '.col = 9, .row = 4', '.char(99)', '.resize(Size{ .cols = 120, .rows = 40 })', '(nothing for 2 s)',
                    '\x1b[?1049l']
            missing = [w for w in want if w not in text]
            if status != 0 or missing:
                fails.append(f'{" ".join(how) or "blocking"}: exit status {status}, missing {missing}:\n{text}')
    return fails


def packages_check() -> list[str]:
    """tests/packages/: app/main.nox imports packages by name (app/build.nox
    has their folders); one wraps a native library built here first. Then
    `nox fetch --save` downloads two of them, as a tar.gz and a zip, from a
    server on this machine, into a cache folder of its own, and the build
    uses them; a wrong hash stops the build."""
    import http.server, shutil, tarfile, threading, zipfile
    cc = shutil.which('cc') or shutil.which('gcc') or shutil.which('clang')
    if cc is None or sys.platform == 'win32':
        return []                         # (the native library is built with a Unix cc)
    fails = []
    want = 'hello, packages\narea 12, twice 42, triple 15\n'
    with tempfile.TemporaryDirectory() as tmp:
        here = os.path.join(tmp, 'packages')
        shutil.copytree(os.path.join(ROOT, 'tests', 'packages'), here)
        lib = os.path.join(here, 'mathc', 'lib')
        os.makedirs(lib)
        subprocess.run([cc, '-c', os.path.join(here, 'mathc', 'mul.c'), '-o', os.path.join(tmp, 'mul.o')], check=True)
        subprocess.run(['ar', 'rcs', os.path.join(lib, 'libmulc.a'), os.path.join(tmp, 'mul.o')], check=True)
        env = {'NOX_CACHE_DIR': os.path.join(tmp, 'cache'), 'NO_PROXY': '127.0.0.1'}
        r = nox('run', os.path.join(here, 'app', 'main.nox'), env=env)
        if r.returncode != 0 or r.stdout != want:
            fails.append(f'app/main.nox with .path packages: exit {r.returncode}\n{r.stdout}{r.stderr}')
        r = nox('check', os.path.join(here, 'app', 'missing.nox'), env=env)
        if r.returncode == 0 or "has no `.colours` in its `deps`" not in r.stderr:
            fails.append(f'app/missing.nox: expected the missing package, got exit {r.returncode}\n{r.stderr}')
        # the same packages from a server: greet-1.0.tar.gz (one top
        # folder, stripped) and shapes.zip
        served = os.path.join(tmp, 'served')
        os.makedirs(served)
        with tarfile.open(os.path.join(served, 'greet-1.0.tar.gz'), 'w:gz') as tar:
            tar.add(os.path.join(here, 'greet'), arcname='greet-1.0')
        with zipfile.ZipFile(os.path.join(served, 'shapes.zip'), 'w', zipfile.ZIP_DEFLATED) as z:
            z.write(os.path.join(here, 'shapes', 'shapes.nox'), 'shapes.nox')

        class Quiet(http.server.SimpleHTTPRequestHandler):
            def __init__(self, *a, **k):
                super().__init__(*a, directory=served, **k)

            def log_message(self, *a):
                pass
        server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Quiet)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            base = f'http://127.0.0.1:{server.server_address[1]}'
            app = os.path.join(tmp, 'fetched')
            os.makedirs(app)
            main = os.path.join(app, 'main.nox')
            shutil.copy(os.path.join(here, 'app', 'main.nox'), main)
            manifest = os.path.join(app, 'build.nox')
            with open(manifest, 'w', encoding='utf-8') as f:
                f.write(f'deps := .{{\n    .mathc = .{{ .path = "{here}/mathc", .lib = "lib" }},\n}};\n')
            saves = []
            for name, file in [('greet', 'greet-1.0.tar.gz'), ('geometry', 'shapes.zip')]:
                saves.append(subprocess.run([*COMPILER, 'fetch', '--save', name, f'{base}/{file}'], cwd=app,
                                            capture_output=True, text=True, env={**os.environ, **env}))
            text = open(manifest, encoding='utf-8').read()
            if any(s.returncode for s in saves) or '.strip = 1' not in text or text.count('sha256-') != 2:
                fails.append('nox fetch --save: ' + ''.join(s.stderr for s in saves) + text)
            text = text.replace('.strip = 1 }', '.strip = 1, .include = "include" }')
            text = text.replace('shapes.zip", .hash', 'shapes.zip", .root = "shapes.nox", .hash')
            with open(manifest, 'w', encoding='utf-8') as f:
                f.write(text)
            r = nox('run', main, env=env)
            if r.returncode != 0 or r.stdout != want or 'fetching' in r.stderr:
                fails.append(f'fetched packages (kept in the cache by --save): exit {r.returncode}\n{r.stdout}{r.stderr}')
            shutil.rmtree(os.path.join(tmp, 'cache'))
            r = nox('run', main, env=env)
            if r.returncode != 0 or r.stdout != want or r.stderr.count('fetching') != 2:
                fails.append(f'fetched again into an empty cache: exit {r.returncode}\n{r.stdout}{r.stderr}')
            digest = text.split('sha256-')[2][:64]
            with open(manifest, 'w', encoding='utf-8') as f:
                f.write(text.replace(digest, digest[::-1]))
            shutil.rmtree(os.path.join(tmp, 'cache'))
            r = nox('run', main, env=env)
            if r.returncode == 0 or "gave other bytes than build.nox's hash says" not in r.stderr:
                fails.append(f'a wrong hash: expected an error, got exit {r.returncode}\n{r.stderr}')
            # a download per target: `.targets`, written by --save --target
            host = subprocess.run([*COMPILER, 'version'], capture_output=True, text=True).stdout.split()[-1]
            other = 'aarch64-macos' if host != 'aarch64-macos' else 'x86_64-linux'
            with open(manifest, 'w', encoding='utf-8') as f:
                f.write(f'deps := .{{\n    .mathc = .{{ .path = "{here}/mathc", .lib = "lib" }},\n}};\n')
            saves = []
            for target in [other, host]:
                saves.append(subprocess.run([*COMPILER, 'fetch', '--save', 'greet', f'{base}/greet-1.0.tar.gz', '--target', target],
                                            cwd=app, capture_output=True, text=True, env={**os.environ, **env}))
            saves.append(subprocess.run([*COMPILER, 'fetch', '--save', 'geometry', f'{base}/shapes.zip'], cwd=app,
                                        capture_output=True, text=True, env={**os.environ, **env}))
            text = open(manifest, encoding='utf-8').read()
            if any(s.returncode for s in saves) or f'.@"{host}" = .{{ .url' not in text or f'.@"{other}"' not in text:
                fails.append('nox fetch --save --target: ' + ''.join(s.stderr for s in saves) + text)
            text = text.replace('.greet = .{ .targets', '.greet = .{ .include = "include", .targets')
            text = text.replace('shapes.zip", .hash', 'shapes.zip", .root = "shapes.nox", .hash')
            with open(manifest, 'w', encoding='utf-8') as f:
                f.write(text)
            r = nox('run', main, env=env)
            if r.returncode != 0 or r.stdout != want:
                fails.append(f'.targets: exit {r.returncode}\n{r.stdout}{r.stderr}\n{text}')
            r = nox('check', main, '--target', 'riscv64-linux', env=env)
            if r.returncode == 0 or 'no download of it for riscv64-linux' not in r.stderr:
                fails.append(f'.targets without the target: expected an error, got exit {r.returncode}\n{r.stderr}')
        finally:
            server.shutdown()
    return fails


# The cases that check the whole repository, after the files: (name, check).
WHOLE = [
    ('editors/ (tools/editors.py)', lambda: tool_check('editors.py')),
    ('compiler/grammar.nox (tools/gen_grammar.py)', lambda: tool_check('gen_grammar.py')),
    ('lib/builtin/ryu_tables.nox (tools/gen_ryu.py)', lambda: tool_check('gen_ryu.py')),
    ('tests/lang/wide_integers.nox (tools/gen_wide_test.py)', lambda: tool_check('gen_wide_test.py')),
    ('tests/freestanding/mps2_an385.nox (tools/svd2nox.py)', lambda: tool_check('svd2nox.py')),
    ('nox fmt (standard format)', lambda: format_check()),
    ('library (lib/ and compiler/ checked whole)', lambda: library_check()),
    ('nox lsp (tests/ide/check.py)', lsp_check),
    ('nox size (compiler/size.nox)', size_check),
    ('nox test --fuzz, --coverage, --bench (tests/testing/)', testing_tools_check),
    ('examples/term_events.nox in a pseudo-terminal', term_check),
    ('nox translate-c (tests/translate_c/)', translate_c_check),
    ('packages (tests/packages/, nox fetch)', packages_check),
    ('windows (tools/check_windows.py)', windows_check),
    ('wasm32-wasi (through wasmtime)', lambda: target_check('wasm32-wasi', 'wasmtime')),
    ('examples/gpu (WebGPU through wgpu-native, with NOX_WGPU)', gpu_check),
]


def needs_c(fails: list[str]) -> bool:
    """Whether a case failed only for want of a C compiler, which this
    machine lacks (the compiler says "no C compiler")."""
    return NO_CC and bool(fails) and all('no C compiler' in m for m in fails)


def main():
    global COMPILER, TIMEOUT, BACKEND, NO_CC
    import shutil
    ap = argparse.ArgumentParser(description='Runs the Nox test suite.')
    ap.add_argument('pattern', nargs='?', default='', help='only the cases whose name contains this')
    ap.add_argument('--compiler', metavar='CMD',
                    help='the compiler to test (default: bin/nox, built first if compiler/ or lib/ changed)')
    ap.add_argument('--timeout', type=float, default=TIMEOUT, metavar='SECONDS',
                    help=f'a compiler command (a build and its run) still running after this fails (default: {TIMEOUT})')
    ap.add_argument('--backend', choices=['c', 'native'],
                    help='the code generator for programs built for this computer (default: c, which every target has, '
                         'though the compiler builds debug programs natively on x86-64 Linux)')
    args = ap.parse_args()
    pattern = args.pattern.replace('\\', '/')
    TIMEOUT = args.timeout
    NO_CC = not any(shutil.which(c) for c in ('gcc', 'cc', 'clang'))
    BACKEND = args.backend or ('native' if NO_CC else 'c')
    if NO_CC:
        print(f'No C compiler here: programs built with --backend {BACKEND}, the cases that need C skipped.', flush=True)
    if args.compiler:
        COMPILER = compiler_command(args.compiler)
    else:
        sys.path.insert(0, os.path.join(ROOT, 'bootstrap'))
        import build
        if not build.build():
            return 1
        COMPILER = [build.NOX]
    results = []
    skipped = []

    def record(name: str, fails: list[str]):
        if needs_c(fails):
            skipped.append(name)
            print('SKIP ' + name + ' (needs a C compiler)', flush=True)
            return
        results.append((name, fails))
        print(('PASS ' if not fails else 'FAIL ') + name, flush=True)
    with tempfile.TemporaryDirectory() as tmp:
        for name, src, want in doc_cases():
            if pattern in name:
                path = os.path.join(tmp, f'doc_{len(results)}.nox')
                with open(path, 'w', encoding='utf-8') as f:
                    f.write(src)
                record(name, check_program(path, src, want))
    for rel, path in file_cases():
        name = rel.replace(os.sep, '/')
        if pattern in name:
            record(name, run_file(rel, path))
    for name, check in WHOLE:
        if pattern in name:
            record(name, check())
    failed = [(n, f) for n, f in results if f]
    for name, fails in failed:
        print(f'\nFAIL {name}')
        for msg in fails:
            print('\n'.join('    ' + l for l in msg.splitlines()))
    without = f', {len(skipped)} skipped (no C compiler)' if skipped else ''
    print(f'\n{len(results) - len(failed)} passed, {len(failed)} failed{without}')
    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main())
