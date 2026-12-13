"""Writes compiler/grammar.nox, the grammar tables (grammar/*.json) as
Nox constants, for the compiler written in Nox (stage 1).

    python tools/gen_grammar.py          write compiler/grammar.nox
    python tools/gen_grammar.py --check  exit 1 if it isn't up to date

The JSON stays the source: edit it, then run this. The lexer's regular
expressions (token patterns, escapes' and format specs' shapes) are left
out: stage 1 scans those by hand, and the shared test suite keeps both
lexers in agreement.
"""
from __future__ import annotations

import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GRAMMAR = os.path.join(ROOT, 'grammar')
OUT = os.path.join(ROOT, 'compiler', 'grammar.nox')


def load(name: str) -> dict:
    with open(os.path.join(GRAMMAR, name + '.json'), encoding='utf-8') as f:
        return json.load(f)


LEX, OPS, TYPES, BACKEND = load('lexicon'), load('operators'), load('types'), load('backend')
KEYWORDS = set(LEX['keywords'])


def s(text: str) -> str:
    """A `*str` literal."""
    return json.dumps(text, ensure_ascii=False) + '&'


def ident(name: str) -> str:
    """A name as Nox writes it: `@"..."` for keywords and symbols."""
    if re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]*', name) and name not in KEYWORDS:
        return name
    return '@' + json.dumps(name)


def strs(items) -> str:
    return '[' + ', '.join(s(x) for x in items) + ']'


def lines_of(items: list[str], indent='    ') -> str:
    return '[\n' + ''.join(f'{indent}{x},\n' for x in items) + ']'


def const_name(*parts: str) -> str:
    return '_'.join(re.sub(r'[^A-Za-z0-9]+', '_', p).upper() for p in parts)


def comment(text: str) -> list[str]:
    """`text` as `//` lines of at most 76 columns."""
    out, line = [], '//'
    for word in text.split():
        if len(line) + 1 + len(word) > 76:
            out.append(line)
            line = '//'
        line += ' ' + word
    return out + [line]


def enum(name: str, variants: list[str]) -> str:
    return f'{name} := union {{\n' + ''.join(f'    {ident(v)}:,\n' for v in variants) + '};'


def lookup(name: str, table: str) -> str:
    return (f'{name}.parse := proc(text: *str) -> ?Self {{\n'
            f'    for v: in {table}& {{\n'
            f'        if v*.tag_name().eq(text) {{\n'
            f'            return v*;\n'
            f'        }}\n'
            f'    }}\n'
            f'    return null;\n'
            f'}};')


def generate() -> str:
    out: list[str] = [
        '// Generated from grammar/*.json by tools/gen_grammar.py: don\'t edit;',
        '// edit the JSON and run the tool. The language\'s surface (keywords,',
        '// symbols, operators, builtin types, the C backend\'s names) as constants,',
        '// for the compiler written in Nox.',
        'std := import("std.nox");',
        'using std.prelude;',
        '',
    ]
    add = out.append

    # ------------------------------------------------------------ lexicon
    keywords = LEX['keywords']
    symbols = sorted(LEX['symbols'], key=len, reverse=True)       # stable: longest first
    add('// ---- lexicon')
    add('')
    add('// The keywords: `k.tag_name()` is its text, `Keyword.parse(text)` the reverse.')
    add(enum('Keyword', keywords))
    add(f'KEYWORDS: [{len(keywords)}]Keyword = ' + lines_of([f'.{ident(k)}' for k in keywords]) + ';')
    add(lookup('Keyword', 'KEYWORDS'))
    add('')
    add('// The symbols, longest first: a lexer takes the first one that matches.')
    add(enum('Symbol', symbols))
    add(f'SYMBOLS: [{len(symbols)}]Symbol = ' + lines_of([f'.{ident(x)}' for x in symbols]) + ';')
    add(lookup('Symbol', 'SYMBOLS'))
    add('')
    add(f'LINE_COMMENT := {json.dumps(LEX["line_comment"])};')
    add('')
    add('// `\\n` and the others: the letter after the backslash, and the byte.')
    add('Escape := struct { letter: u8, byte: u8 };')
    esc = [f'Escape{{ .letter = {ord(k)}, .byte = {v} }}' for k, v in LEX['escapes'].items()]
    add(f'ESCAPES: [{len(esc)}]Escape = ' + lines_of(esc) + ';')
    add('')
    add('// The words after `struct.`, `union.`, `proc.` and `static.`.')
    add('Modifier := struct { keyword: Keyword, word: *str };')
    mods = [f'Modifier{{ .keyword = .{ident(k)}, .word = {s(w)} }}'
            for k, ws in LEX['modifiers'].items() for w in ws]
    add(f'MODIFIERS: [{len(mods)}]Modifier = ' + lines_of(mods) + ';')
    add('')
    add('// Editors\' highlighting groups: a word and its group.')
    add('Highlight := struct { group: *str, word: *str };')
    hl = [f'Highlight{{ .group = {s(g)}, .word = {s(w)} }}' for g, ws in LEX['highlight'].items() for w in ws]
    add(f'HIGHLIGHT: [{len(hl)}]Highlight = ' + lines_of(hl) + ';')
    add('')

    # ------------------------------------------------------------ operators
    levels = OPS['levels']
    power = {name: i + 1 for i, name in enumerate(levels)}
    add('// ---- operators')
    add('')
    add('// Precedence levels, loosest first; a level\'s binding power is its')
    add('// index + 1 (higher binds tighter).')
    add(enum('Level', levels))
    add(f'LEVELS: [{len(levels)}]Level = ' + lines_of([f'.{ident(x)}' for x in levels]) + ';')
    add('')
    add('// Binary operators (symbols and keywords: `and`, `or`, `orelse`).')
    add('Binary := struct { op: *str, level: Level, power: u8 };')
    bins = [f'Binary{{ .op = {s(op)}, .level = .{ident(lv)}, .power = {power[lv]} }}'
            for op, lv in OPS['binary'].items()]
    add(f'BINARY: [{len(bins)}]Binary = ' + lines_of(bins) + ';')
    for key in ('assign', 'prefix', 'range'):
        items = OPS[key]
        add(f'{key.upper()}_OPS: [{len(items)}]Symbol = [{", ".join("." + ident(x) for x in items)}];')
    add('')
    add('// Operator classes (`T.supports(.arithmetic)`) and the arithmetic modes')
    add('// (`i32.wrapping.add`): a name and its operators.')
    add('Group := struct { name: *str, items: *[]*str };')
    groups = []
    for prefix, table in (('CLASS', OPS['classes']), ('MODE', OPS['modes'])):
        for name, items in table.items():
            cname = const_name(prefix, name)
            add(f'{cname} := {strs(items)};')
            groups.append((prefix, f'Group{{ .name = {s(name)}, .items = {cname}& }}'))
    for prefix, title in (('CLASS', 'OPERATOR_CLASSES'), ('MODE', 'ARITH_MODES')):
        g = [x for p, x in groups if p == prefix]
        add(f'{title}: [{len(g)}]Group = ' + lines_of(g) + ';')
    add('')
    add('// Operators spelled differently in C.')
    add('Spelling := struct { nox: *str, c: *str };')
    cop = [f'Spelling{{ .nox = {s(k)}, .c = {s(v)} }}' for k, v in OPS['c'].items()]
    add(f'C_OPERATORS: [{len(cop)}]Spelling = ' + lines_of(cop) + ';')
    add('')

    # ------------------------------------------------------------ types
    add('// ---- builtin types')
    add('')
    add('IntType := struct { name: *str, bits: u16, signed: bool, c: *str };')
    ints = [f'IntType{{ .name = {s(t["name"])}, .bits = {t["bits"]}, .signed = {str(t["signed"]).lower()}, '
            f'.c = {s(t["c"])} }}' for t in TYPES['integers']]
    add(f'INTEGERS: [{len(ints)}]IntType = ' + lines_of(ints) + ';')
    add('// `precision`: bits of the significand, its leading bit included;')
    add('// `max_exp`: one more than the largest exponent (C\'s `FLT_MAX_EXP`).')
    add('FloatType := struct { name: *str, bits: u16, c: *str, suffix: *str, precision: u16, max_exp: u32 };')
    fl = [f'FloatType{{ .name = {s(t["name"])}, .bits = {t["bits"]}, .c = {s(t["c"])}, .suffix = {s(t["suffix"])}, '
          f'.precision = {t["precision"]}, .max_exp = {t["max_exp"]} }}' for t in TYPES['floats']]
    add(f'FLOATS: [{len(fl)}]FloatType = ' + lines_of(fl) + ';')
    add('// The types untyped constants get by default.')
    for k, v in TYPES['defaults'].items():
        add(f'DEFAULT_{k.upper()} := {s(v)};')
    add(f'ODD_INT_MAX_BITS: u16 = {TYPES["odd_int_max_bits"]};')
    add('')
    add('// What each kind of type already binds, as lib/builtin.nox declares it:')
    add('// on the type (`T.size`, `i32.min`; `every`: all types) and on its')
    add('// values (`s.len`, `o.has`). Declaring one again, attached to a type of')
    add('// that kind, is an error; a quoted name (`@"size"`) is never a builtin,')
    add('// so it names one of your own. Fields and variants are never members of')
    add('// the type: they can have any name but `type`.')
    add('KindMembers := struct { kind: *str, names: *[]*str };')
    for key, title in (('members', 'TYPE_MEMBERS'), ('value_members', 'VALUE_MEMBERS')):
        rows = []
        for kind, names in TYPES[key].items():
            cname = const_name('VM' if key == 'value_members' else 'TM', kind)
            add(f'{cname} := {strs(names)};')
            rows.append(f'KindMembers{{ .kind = {s(kind)}, .names = {cname}& }}')
        add(f'{title}: [{len(rows)}]KindMembers = ' + lines_of(rows) + ';')
    add('')

    # ------------------------------------------------------------ backend
    add('// ---- the C backend')
    add('')
    add('// Names a C identifier made from a Nox name must avoid.')
    add(f'C_KEYWORDS: [{len(BACKEND["c_keywords"])}]*str = ' + lines_of([s(x) for x in BACKEND['c_keywords']]) + ';')
    add('// Field names the generated C uses itself (tags, payloads, slices).')
    add(f'RESERVED_FIELDS: [{len(BACKEND["reserved_fields"])}]*str = {strs(BACKEND["reserved_fields"])};')
    add('// `proc.callconv(name)`: the C attribute written before the name.')
    add('CallConv := struct { name: *str, attribute: *str };')
    cc = [f'CallConv{{ .name = {s(k)}, .attribute = {s(v)} }}' for k, v in BACKEND['callconv'].items()]
    add(f'CALLCONVS: [{len(cc)}]CallConv = ' + lines_of(cc) + ';')
    add('')
    add('// The C types of `import("c")`. An integer is as wide as the C type')
    add('// `size_of` (a target fact), between `min_bits` and `max_bits`; `char`\'s')
    add('// signedness is the target\'s. A float is `float_bits` wide, 0 for C\'s')
    add('// `long double` (the target\'s). An alias names a Nox type.')
    add('CKind := union { integer:, float:, alias: };')
    add('Signedness := union { signed:, unsigned:, as_char: };')
    add('CType := struct {')
    add('    name: *str,')
    add('    kind: CKind,')
    add('    c: *str = ""&,')
    add('    size_of: *str = ""&,')
    add('    signedness: Signedness = .unsigned,')
    add('    min_bits: u16 = 0,')
    add('    max_bits: u16 = 0,')
    add('    float_bits: u16 = 0,')
    add('    alias: *str = ""&,')
    add('};')
    ct = []
    for name, d in BACKEND['c_types'].items():
        if 'alias' in d:
            ct.append(f'CType{{ .name = {s(name)}, .kind = .alias, .alias = {s(d["alias"])} }}')
        elif 'float' in d:
            bits = d['float'] if isinstance(d['float'], int) else 0
            ct.append(f'CType{{ .name = {s(name)}, .kind = .float, .c = {s(d["c"])}, .float_bits = {bits} }}')
        else:
            sg = {True: 'signed', False: 'unsigned', 'char': 'as_char'}[d['signed']]
            ct.append(f'CType{{ .name = {s(name)}, .kind = .integer, .c = {s(d["c"])}, .size_of = {s(d["bits"])}, '
                      f'.signedness = .{sg}, .min_bits = {d["range"][0]}, .max_bits = {d["range"][1]} }}')
    add(f'C_TYPES: [{len(ct)}]CType = ' + lines_of(ct) + ';')
    add('')
    add('// Known targets (`--target ARCH-OS`), for when no C compiler can describe')
    add('// them: data model, `long double` width (64, 80 or 128), whether `char`')
    add('// is signed, cross compilers to try, Clang\'s triple, the C compiler\'s')
    add('// flags for it, how to run a program.')
    add('Target := struct {')
    add('    name: *str,')
    add('    model: *str,')
    add('    long_double: u16,')
    add('    char_signed: bool = true,')
    add('    cc: *[]*str,')
    add('    clang: *str,')
    add('    cflags: *[]*str,')
    add('    run: *[]*str,')
    add('};')
    tg = []
    for name, d in BACKEND['targets'].items():
        base = const_name('TARGET', name)
        add(f'{base}_CC := {strs(d["cc"])};' if d['cc'] else f'{base}_CC: [0]*str = [];')
        add(f'{base}_RUN := {strs(d["run"])};' if d['run'] else f'{base}_RUN: [0]*str = [];')
        add(f'{base}_CFLAGS := {strs(d["cflags"])};' if d.get('cflags') else f'{base}_CFLAGS: [0]*str = [];')
        signed = '' if d.get('char_signed', True) else ', .char_signed = false'
        tg.append(f'Target{{ .name = {s(name)}, .model = {s(d["model"])}, .long_double = {d["long_double"]}{signed}, '
                  f'.cc = {base}_CC&, .clang = {s(d["clang"])}, .cflags = {base}_CFLAGS&, .run = {base}_RUN& }}')
    add(f'TARGETS: [{len(tg)}]Target = ' + lines_of(tg) + ';')
    add('')
    cc = BACKEND['cc']
    add('// The C compiler: the ones to look for, the flags every build passes,')
    add('// the flags of each build mode, the libraries linked by default, and')
    add('// the flags added with --sanitize.')
    add(f'CC_CANDIDATES := {strs(cc["candidates"])};')
    add('CC_FLAGS := ' + lines_of([s(x) for x in cc['flags']]) + ';')
    add('Mode := struct { name: *str, flags: *[]*str };')
    modes = []
    for name, flags in cc['mode_flags'].items():
        cname = const_name('MODE', name, 'FLAGS')
        add(f'{cname} := {strs(flags)};')
        modes.append(f'Mode{{ .name = {s(name)}, .flags = {cname}& }}')
    add(f'MODES: [{len(modes)}]Mode = ' + lines_of(modes) + ';')
    add(f'CC_LIBS := {strs(cc["libs"])};')
    add(f'SANITIZE_FLAGS := {strs(cc["sanitize_flags"])};')
    add('')
    add('// The exit code of a panic (`builtin.panic_exit_code()`).')
    add(f'PANIC_EXIT_CODE: u8 = {BACKEND["panic_exit_code"]};')
    names = [m.group(1) for line in out if (m := re.match(r'([A-Za-z_]\w*)(?: :=|:) ', line))
             and m.group(1) != 'std' and not m.group(1).startswith(('CLASS_', 'MODE_', 'TARGET_'))]  # helpers
    i = out.index('using std.prelude;') + 1
    out[i:i] = ['', 'export {', *[f'    {n},' for n in names], '}']
    return '\n'.join(out) + '\n'


def main():
    text = generate()
    if '--check' in sys.argv:
        old = open(OUT, encoding='utf-8').read() if os.path.exists(OUT) else ''
        if old.replace('\r\n', '\n') != text:
            print('compiler/grammar.nox is out of date: run `python tools/gen_grammar.py`')
            sys.exit(1)
        return
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, 'w', encoding='utf-8', newline='\n') as f:
        f.write(text)


if __name__ == '__main__':
    main()
