"""Writes lib/std/os/linux_syscalls.nox, the Linux system call numbers of
each CPU std builds for (`std.os.linux.SYS` is the target's table), from
the kernel's own headers as each CPU's C compiler reads them: every
`__NR_name` that <asm/unistd.h> defines, its value worked out by the
preprocessor. Run it again with newer kernel headers to add new calls:

    python3 tools/gen_linux_syscalls.py

It needs the C compilers of the targets (`gcc`, `i686-linux-gnu-gcc` or
`gcc -m32`, `aarch64-linux-gnu-gcc`, `arm-linux-gnueabihf-gcc`,
`riscv64-linux-gnu-gcc`; on Ubuntu the gcc-ARCH-linux-gnu packages).
"""
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'lib', 'std', 'os', 'linux_syscalls.nox')

# the table's name, and C compilers that read its headers (the first found)
CPUS = [
    ('x86_64', [['x86_64-linux-gnu-gcc'], ['gcc', '-m64']]),
    ('x86', [['i686-linux-gnu-gcc'], ['gcc', '-m32', '-I/usr/include/x86_64-linux-gnu']]),
    ('aarch64', [['aarch64-linux-gnu-gcc']]),
    ('arm', [['arm-linux-gnueabihf-gcc']]),
    ('riscv64', [['riscv64-linux-gnu-gcc']]),
]

KEYWORDS = {'align', 'and', 'break', 'by', 'compl', 'continue', 'defer', 'do', 'else', 'export', 'extern', 'false',
            'for', 'if', 'in', 'linksection', 'mut', 'namespace', 'noalias', 'null', 'or', 'orelse', 'proc', 'return',
            'static', 'struct', 'switch', 'true', 'try', 'undefined', 'union', 'using', 'volatile', 'while', 'with'}


def numbers(cc: list[str]) -> dict[str, int]:
    """name -> number of every __NR_name the CPU's <asm/unistd.h> defines."""
    macros = subprocess.run(cc + ['-dM', '-E', '-x', 'c', '-'], input='#include <asm/unistd.h>\n',
                            capture_output=True, text=True, check=True).stdout
    names = sorted({m.group(1) for m in re.finditer(r'^#define __NR_(\w+) ', macros, re.M)})
    probe = '#include <asm/unistd.h>\n' + ''.join(f'NOX_NR {n} __NR_{n}\n' for n in names)
    expanded = subprocess.run(cc + ['-E', '-P', '-x', 'c', '-'], input=probe,
                              capture_output=True, text=True, check=True).stdout
    out = {}
    for m in re.finditer(r'^NOX_NR (\w+) (.+)$', expanded, re.M):
        name, value = m.group(1), m.group(2).strip()
        if not re.fullmatch(r'[0-9()+\s]+', value):
            continue                      # not a number (__NR_syscalls of some, a macro name left)
        out[name] = eval(value)
    out.pop('syscalls', None)             # the count, not a call
    return out


def main() -> int:
    tables = []
    for cpu, choices in CPUS:
        found = None
        for cc in choices:
            try:
                found = numbers(cc)
                break
            except (OSError, subprocess.CalledProcessError):
                continue
        if found is None:
            tried = ', '.join(' '.join(cc) for cc in choices)
            print(f'gen_linux_syscalls: no C compiler reads the headers of {cpu} (tried {tried})', file=sys.stderr)
            return 1
        tables.append((cpu, found))
    lines = [
        '// The Linux system call numbers of each CPU, as the kernel\'s headers',
        '// (<asm/unistd.h>) define them: `std.os.linux.SYS` is the target\'s table',
        '// (`syscall(SYS.write, (fd, ptr, len))`). Written by',
        '// tools/gen_linux_syscalls.py; run it again for newer kernels.',
        '',
        'export { x86_64, x86, aarch64, arm, riscv64 }',
    ]
    for cpu, table in tables:
        lines.append('')
        lines.append(f'{cpu} := namespace {{')
        for name, n in sorted(table.items(), key=lambda kv: (kv[1], kv[0])):
            shown = f'@"{name}"' if name in KEYWORDS else name
            lines.append(f'    {shown} := {n};')
        lines.append('};')
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, 'w', encoding='utf-8', newline='\n') as f:
        f.write('\n'.join(lines) + '\n')
    print(f'wrote {os.path.relpath(OUT, ROOT)}: ' + ', '.join(f'{cpu} {len(t)}' for cpu, t in tables))
    return 0


if __name__ == '__main__':
    sys.exit(main())
