"""Writes a chip package, a Nox module, from the chip's CMSIS-SVD file (the
XML description vendors publish for each microcontroller): its
interrupts, which a program names in `options.interrupts` once its root
file exports the package as `chip` (lib/std/start/cortex_m.nox builds the
vector table from it), and its peripherals' registers, typed:

    export { options, chip }
    chip := import("stm32f411.nox");
    options := std.Options{ .interrupts = .{ .USART1 = received& } };

    chip.TIM2*.ARR = 999;                        // a register without fields: a number
    chip.TIM2*.CR1.CEN = true;                   // a field: the register read, changed, written
    chip.TIM2*.CR1 = .{ .CEN = true, .URS = true };  // written whole, the rest at its reset value

The package declares `Interrupts` (the core's exceptions, then the chip's
interrupts by number, each a `?*proc()`), `irq_count` and `irqs(set)`,
the handlers of IRQ 0, 1, ... in order. Each peripheral is a pointer
constant, `TIM2 := (*mut volatile TIM2_Registers).from(0x4000_0000);`, to a
`struct.ordered` of its registers at their offsets; a register with
fields is a `struct.packed` (a 1-bit field a `bool`), whose fields
default to the register's reset value; one with fields a write of 1
changes (`modifiedWriteValues` oneToClear, oneToSet or oneToToggle:
status flags) says which bits, `struct.packed.ones_clear(mask)`, and
writing one field writes them as 0 (`chip.UART0*.STATE.TXOVERRUN = true`
clears that flag alone); registers at the same address
(one read, one written) are a `using` `union.raw`, so both names work;
`dim` registers are arrays (or numbered, `CCR%s` -> CCR1, CCR2...);
clusters are structs of their own. A peripheral `derivedFrom` another
has its type. Registers are read and written whole, never a byte at a
time (language.md, Types: volatile pointers).

With `--flash` and `--ram` (SVD files don't say where memory is; the
chip's datasheet does) it also gives `flash_origin`, `flash_size`,
`ram_origin` and `ram_size`, from which the build writes the linker
script when `-T` names none.

    python tools/svd2nox.py CHIP.svd [-o OUT.nox] [--flash ORIGIN:SIZE --ram ORIGIN:SIZE]
        write the package (default: the device's name, lowercased, next
        to the SVD); sizes in bytes, or with K or M: `--flash 0x08000000:512K`
    python tools/svd2nox.py --check                 exit 1 if tests/freestanding/mps2_an385.nox
                                                    isn't what tests/freestanding/mps2_an385.svd gives
"""
from __future__ import annotations

import json
import os
import re
import sys
import xml.etree.ElementTree as ET

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SAMPLE_SVD = os.path.join(ROOT, 'tests', 'freestanding', 'mps2_an385.svd')
SAMPLE_NOX = os.path.join(ROOT, 'tests', 'freestanding', 'mps2_an385.nox')
SAMPLE_MEMORY = {'flash': (0x0000_0000, 4 << 20), 'ram': (0x2000_0000, 4 << 20)}   # QEMU's mps2-an385

# `modifiedWriteValues` of the fields a write of 0 leaves as they are and a
# write of 1 changes (`struct.packed.ones_clear`): written as 0 when another
# field of the register is written.
ONES = ('oneToClear', 'oneToSet', 'oneToToggle')

# The core's exceptions, as lib/std/start/cortex_m.nox's `Core` names them.
CORE = ['NMI', 'HardFault', 'MemManage', 'BusFault', 'UsageFault', 'SVC', 'DebugMon', 'PendSV', 'SysTick']


def keywords() -> set[str]:
    with open(os.path.join(ROOT, 'grammar', 'lexicon.json'), encoding='utf-8') as f:
        return set(json.load(f)['keywords'])


def text(e: ET.Element, tag: str) -> str | None:
    found = e.find(tag)
    return None if found is None or found.text is None else ' '.join(found.text.split())


def interrupts(root: ET.Element) -> dict[int, tuple[str, str]]:
    """IRQ number -> (name, description): every peripheral's `<interrupt>`,
    the first name for a number listed twice."""
    out: dict[int, tuple[str, str]] = {}
    for p in root.iter('peripheral'):
        for irq in p.findall('interrupt'):
            name, value = text(irq, 'name'), text(irq, 'value')
            if name is None or value is None:
                continue
            n = int(value, 0)
            if n not in out:
                out[n] = (name, text(irq, 'description') or '')
    return out


def ident(name: str, reserved: set[str]) -> str:
    if re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]*', name) and name not in reserved:
        return name
    return f'@"{name}"'


def region(spec: str) -> tuple[int, int]:
    """`0x08000000:512K` -> (origin, size)."""
    origin, _, size = spec.partition(':')
    scale = {'K': 1 << 10, 'M': 1 << 20}.get(size[-1:].upper(), 1)
    return int(origin, 0), int(size.rstrip('KkMm'), 0) * scale


def size_text(n: int) -> str:
    for unit, text in ((1 << 20, ' * 1024 * 1024'), (1 << 10, ' * 1024')):
        if n >= unit and n % unit == 0:
            return f'{n // unit}{text}'
    return str(n)


def hex_text(n: int) -> str:
    digits = f'{n:08X}'
    return '0x' + '_'.join(digits[i:i + 4] for i in range(0, len(digits), 4))


def number(e: ET.Element, tag: str, default: int | None = None) -> int | None:
    found = text(e, tag)
    if found is None:
        return default
    if found[:2].lower() == '0x':
        return int(found, 16)
    if found.startswith('#'):
        return int(found[1:], 2)
    return int(found, 10)                   # (`0010` too: decimal)


def type_name(*parts: str) -> str:
    return '_'.join(re.sub(r'[^A-Za-z0-9_]', '_', p) for p in parts if p)


def about(e: ET.Element) -> str:
    return text(e, 'description') or ''


def indexes(e: ET.Element) -> list[str]:
    """The names a `dim` element repeats with (`dimIndex`: `0-3`, `A,B,C`)."""
    dim = number(e, 'dim')
    given = text(e, 'dimIndex')
    if given and re.fullmatch(r'\d+-\d+', given):
        lo, hi = (int(x) for x in given.split('-'))
        return [str(i) for i in range(lo, hi + 1)]
    if given:
        return [x.strip() for x in given.split(',')]
    return [str(i) for i in range(dim or 0)]


def bits_of(f: ET.Element) -> tuple[int, int]:
    """(lowest bit, width) of a field, in any of SVD's three ways."""
    if f.find('bitOffset') is not None:
        return number(f, 'bitOffset'), number(f, 'bitWidth', 1)
    if f.find('lsb') is not None:
        lsb = number(f, 'lsb')
        return lsb, number(f, 'msb') - lsb + 1
    m = re.fullmatch(r'\[(\d+):(\d+)\]', text(f, 'bitRange') or '')
    if not m:
        raise SystemExit(f'field {text(f, "name")}: no bitOffset, lsb or bitRange')
    msb, lsb = int(m.group(1)), int(m.group(2))
    return lsb, msb - lsb + 1


class Member:
    """A register or cluster in a peripheral or cluster: its field there."""

    def __init__(self, name: str, offset: int, size: int, nox_type: str, align: int, note: str):
        self.name, self.offset, self.size, self.type, self.align, self.note = name, offset, size, nox_type, align, note


class Writer:
    """The types of the registers, in the order they are needed."""

    def __init__(self, reserved: set[str]):
        self.reserved = reserved
        self.lines: list[str] = []
        self.types: list[str] = []

    def ident(self, name: str) -> str:
        return ident(name, self.reserved)

    def declare(self, name: str, lines: list[str]) -> str:
        if name in self.types:
            raise SystemExit(f'two types named {name}')
        self.types.append(name)
        self.lines += lines + ['']
        return name

    def fields(self, owner: str, reg: ET.Element, bits: int, reset: int) -> str:
        """The type of a register: a number, or a packed struct of its fields."""
        found = []
        ones = 0             # the bits a write of 1 changes (and a write of 0 leaves)
        for f in reg.iter('field'):
            lsb, width = bits_of(f)
            names = [text(f, 'name')]
            step = number(f, 'dimIncrement', 0)
            if '%s' in names[0]:
                names = [names[0].replace('%s', i) for i in indexes(f)]
            writes = text(f, 'modifiedWriteValues') or text(reg, 'modifiedWriteValues')
            for k, name in enumerate(names):
                found.append((lsb + k * step, width, name, about(f)))
                if writes in ONES:
                    ones |= ((1 << width) - 1) << (lsb + k * step)
        found.sort()
        if not found or (len(found) == 1 and found[0][0] == 0 and found[0][1] == bits):
            return f'u{bits}'
        ones &= (1 << bits) - 1
        lines = [f'{owner} := struct.packed.ones_clear(0x{ones:X}) {{' if ones else f'{owner} := struct.packed {{']
        at = 0
        width_of = max(len(self.ident(n)) for _, _, n, _ in found) + 4
        rows = []
        for lsb, width, name, note in found:
            if lsb < at:
                rows.append(('', f'// {name} (bits {lsb}..{lsb + width - 1}) overlaps the field before: left out'))
                continue
            if lsb > at:
                rows.append((self.reserved_bits(at, lsb - at, reset), ''))
            mask = (1 << width) - 1
            value = (reset >> lsb) & mask
            if width == 1:
                field = f'{self.ident(name)}: bool = {"true" if value else "false"},'
            else:
                field = f'{self.ident(name)}: u{width} = {value},'
            where = f'bit {lsb}' if width == 1 else f'bits {lsb}..{lsb + width - 1}'
            rows.append((field, f'// {where}' + (f': {note}' if note else '')))
            at = lsb + width
        if at > bits:
            raise SystemExit(f'{owner}: fields past bit {bits - 1}')
        if at < bits:
            rows.append((self.reserved_bits(at, bits - at, reset), ''))
        pad = max(len(r[0]) for r in rows) + 2
        for field, note in rows:
            if not field:
                lines.append(f'    {note}')
            elif note:
                lines.append(f'    {field.ljust(pad)}{note}')
            else:
                lines.append(f'    {field}')
        lines.append('};')
        return self.declare(owner, lines)

    @staticmethod
    def reserved_bits(lsb: int, width: int, reset: int) -> str:
        value = (reset >> lsb) & ((1 << width) - 1)
        return f'_{lsb}: {"bool" if width == 1 else f"u{width}"} = {"true" if width == 1 and value else "false" if width == 1 else value},'

    def block(self, owner: str, parent: ET.Element, defaults: dict[str, int]) -> list[Member]:
        """The registers and clusters of a peripheral or cluster."""
        members: list[Member] = []
        for e in parent:
            if e.tag not in ('register', 'cluster'):
                continue
            here = dict(defaults)
            here['size'] = number(e, 'size', here['size'])
            here['resetValue'] = number(e, 'resetValue', here['resetValue'])
            name = text(e, 'name')
            offset = number(e, 'addressOffset', 0)
            if e.tag == 'register':
                bits = here['size']
                if bits not in (8, 16, 32, 64):
                    raise SystemExit(f'{owner}.{name}: a {bits}-bit register')
                nox_type = self.fields(type_name(owner, name.replace('[%s]', '').replace('%s', '')), e, bits, here['resetValue'])
                size = bits // 8
                align = size if nox_type.startswith('u') else 1
            else:
                inner = type_name(owner, name.replace('[%s]', '').replace('%s', ''))
                parts = self.block(inner, e, here)
                stride = number(e, 'dimIncrement')
                nox_type = self.structure(inner, parts, stride)
                size = stride or max(m.offset + m.size for m in parts)
                align = max(m.align for m in parts)
            note = about(e)
            if number(e, 'dim') is None:
                members.append(Member(name, offset, size, nox_type, align, note))
                continue
            names = indexes(e)
            step = number(e, 'dimIncrement')
            if name.endswith('[%s]') and step == size:
                members.append(Member(name[:-4], offset, size * len(names), f'[{len(names)}]{nox_type}', align, note))
            else:
                for k, i in enumerate(names):
                    members.append(Member(name.replace('[%s]', i).replace('%s', i), offset + k * step, size, nox_type, align, note))
        return members

    def structure(self, owner: str, members: list[Member], size: int | None = None, prefix: str | None = None) -> str:
        """A `struct.ordered` of registers at their offsets (`prefix`: of
        the types of registers sharing an address)."""
        members = sorted(members, key=lambda m: (m.offset, -m.size))
        groups: list[list[Member]] = []
        for m in members:
            if groups and m.offset < groups[-1][0].offset + groups[-1][0].size:
                first = groups[-1][0]
                if m.offset != first.offset or m.size != first.size:
                    raise SystemExit(f'{owner}: {m.name} overlaps {first.name} without being at its address')
                groups[-1].append(m)
            else:
                groups.append([m])
        rows = []
        at = 0
        gaps = 0
        for group in groups:
            m = group[0]
            if m.offset > at:
                rows.append((f'_reserved{gaps}: [{m.offset - at}]u8,', ''))
                gaps += 1
            if m.offset % m.align:
                raise SystemExit(f'{owner}.{m.name}: at offset {m.offset}, not a multiple of {m.align}')
            if len(group) == 1:
                field = f'{self.ident(m.name)}: {m.type},'
            else:
                union = type_name(prefix or owner, *[g.name for g in group])
                self.declare(union, [f'{union} := union.raw {{'] +
                             [f'    {self.ident(g.name)}: {g.type},' for g in group] + ['};'])
                field = f'using {type_name(*[g.name for g in group])}: {union},'
            names = ' / '.join(g.name for g in group)
            note = ' / '.join(g.note for g in group if g.note) if len(group) > 1 else m.note
            rows.append((field, f'// 0x{m.offset:02X}' + (f' {names}' if len(group) > 1 else '') + (f': {note}' if note else '')))
            at = m.offset + m.size
        if size is not None and size > at:
            rows.append((f'_reserved{gaps}: [{size - at}]u8,', ''))
        pad = max(len(r[0]) for r in rows) + 2
        lines = [f'{owner} := struct.ordered {{']
        for field, note in rows:
            lines.append(f'    {field.ljust(pad)}{note}' if note else f'    {field}')
        lines.append('};')
        return self.declare(owner, lines)


def peripherals(root: ET.Element, reserved: set[str]) -> tuple[list[str], list[str]]:
    """The lines declaring each peripheral and its registers' types, and
    the names to export."""
    w = Writer(reserved)
    device = {'size': number(root, 'size', 32), 'resetValue': number(root, 'resetValue', 0)}
    by_name = {text(p, 'name'): p for p in root.iter('peripheral')}
    block_of: dict[str, str] = {}
    out: list[str] = []
    names: list[str] = []
    for p in root.iter('peripheral'):
        name = text(p, 'name')
        base = number(p, 'baseAddress')
        source = p
        derived = p.get('derivedFrom')
        if derived and p.find('registers') is None:
            source = by_name.get(derived)
            if source is None:
                raise SystemExit(f'{name}: derived from {derived}, which isn\'t there')
        regs = source.find('registers')
        if regs is None:
            continue
        source_name = text(source, 'name')
        if source_name not in block_of:
            defaults = dict(device)
            defaults['size'] = number(source, 'size', defaults['size'])
            defaults['resetValue'] = number(source, 'resetValue', defaults['resetValue'])
            owner = type_name(text(source, 'headerStructName') or source_name)
            block_of[source_name] = w.structure(f'{owner}_Registers', w.block(owner, regs, defaults), prefix=owner)
        note = about(p) or about(source)
        out.append(f'{ident(name, reserved)} := (*mut volatile {block_of[source_name]}).from({hex_text(base)});' +
                   (f'  // {note}' if note else ''))
        names.append(ident(name, reserved))
    if not out:
        return [], []
    return ['// The peripherals, each a pointer to its registers'] + out + [''] + w.lines, names + w.types


def package(svd_path: str, memory: dict[str, tuple[int, int]] | None = None) -> str:
    root = ET.parse(svd_path).getroot()
    device = text(root, 'name') or os.path.splitext(os.path.basename(svd_path))[0]
    cpu = text(root, 'cpu/name')
    irqs = interrupts(root)
    names = [n for n, _ in irqs.values()]
    clash = sorted({n for n in names if names.count(n) > 1} | (set(names) & set(CORE)))
    if clash:
        raise SystemExit(f'{svd_path}: interrupt names used twice: {", ".join(clash)}')
    reserved = keywords()
    registers, exported = peripherals(root, reserved)
    count = max(irqs) + 1 if irqs else 0
    width = max([len(ident(n, reserved)) for n in names + CORE] + [0])
    lines = [
        f'// The {device}{f" ({cpu})" if cpu else ""}, written by tools/svd2nox.py from',
        f'// {os.path.basename(svd_path)}: its interrupts (the core\'s exceptions, then the',
        '// chip\'s by number), which a root file exporting it as `chip` names in',
        '// `options.interrupts` (lib/std/start/cortex_m.nox), and its registers.',
        'export {',
        '    Interrupts,',
        '    irq_count,',
        '    irqs,',
    ]
    if memory:
        lines += ['    flash_origin,', '    flash_size,', '    ram_origin,', '    ram_size,']
    lines += [f'    {n},' for n in exported]
    lines += [
        '}',
        '',
        'Interrupts := struct {',
    ]
    for name in CORE:
        lines.append(f'    {ident(name, reserved)}: ?*proc() = null,')
    for n in sorted(irqs):
        name, about = irqs[n]
        field = f'    {ident(name, reserved)}: ?*proc() = null,'
        note = f'IRQ {n}' + (f': {about}' if about else '')
        lines.append(f'{field.ljust(width + 25)}// {note}')
    lines += [
        '};',
        '',
        f'irq_count := {count};',
        '',
        '// The handlers of IRQ 0, 1, ... (null: none set, or no interrupt there)',
        f'irqs := proc(set: Interrupts) -> [{count}]?*proc() {{',
        '    return [',
    ]
    for n in range(count):
        lines.append(f'        set.{ident(irqs[n][0], reserved)},' if n in irqs else '        null,')
    lines += ['    ];', '};', '']
    if memory:
        lines += ['// Where flash and RAM are (from the datasheet: SVD files don\'t say)']
        for name in ('flash', 'ram'):
            origin, size = memory[name]
            lines += [f'{name}_origin := {hex_text(origin)};', f'{name}_size := {size_text(size)};']
        lines += ['']
    if registers:
        lines += registers
    return '\n'.join(lines).rstrip('\n') + '\n'


def main(argv: list[str]) -> int:
    if '--check' in argv:
        want = package(SAMPLE_SVD, SAMPLE_MEMORY)
        with open(SAMPLE_NOX, encoding='utf-8') as f:
            if f.read() != want:
                print(f'{os.path.relpath(SAMPLE_NOX, ROOT)} is not what tools/svd2nox.py writes from {os.path.basename(SAMPLE_SVD)}')
                return 1
        return 0
    if not argv or argv[0].startswith('-'):
        print(__doc__)
        return 2
    svd = argv[0]
    out = argv[argv.index('-o') + 1] if '-o' in argv else None
    if out is None:
        device = text(ET.parse(svd).getroot(), 'name') or os.path.splitext(os.path.basename(svd))[0]
        out = os.path.join(os.path.dirname(svd), device.lower() + '.nox')
    memory = None
    if '--flash' in argv or '--ram' in argv:
        if not ('--flash' in argv and '--ram' in argv):
            print('error: --flash and --ram go together')
            return 2
        memory = {name: region(argv[argv.index('--' + name) + 1]) for name in ('flash', 'ram')}
    with open(out, 'w', encoding='utf-8', newline='\n') as f:
        f.write(package(svd, memory))
    print(f'wrote {out}')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
