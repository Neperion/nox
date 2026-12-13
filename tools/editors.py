"""Keeps the editor support in `editors/` in sync with grammar/*.json.

    python tools/editors.py             regenerate the generated parts
    python tools/editors.py --check     exit 1 if anything is out of date
    python tools/editors.py --install   regenerate, then install the VS Code
                                        extension into ~/.vscode/extensions and,
                                        if there is none yet, the workspace's
                                        .vscode/tasks.json

Generated from the grammar: keyword lists (lexicon.json "highlight"), type
names (types.json) and string escapes (lexicon.json "escapes"), in the Kate
file and the TextMate grammar, and editors/vscode/syntaxes/nox.words.json
(read by the VS Code extension's Markdown preview highlighter). The rest of
each file (contexts, regexes for literals and declarations) is written by
hand and kept as is.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import grammar as G  # noqa: E402

KATE = os.path.join(ROOT, 'editors', 'kate', 'nox.xml')
VSCODE = os.path.join(ROOT, 'editors', 'vscode')
TM = os.path.join(VSCODE, 'syntaxes', 'nox.tmLanguage.json')
WORDS = os.path.join(VSCODE, 'syntaxes', 'nox.words.json')      # for the Markdown preview
# the word after `struct.packed.` (`struct.packed.ones_clear(0x1F)`: a register's
# bits a write of 1 clears), which the compiler's parser takes there alone
PACKED_MASK = 'ones_clear'

# lexicon.json highlight group -> TextMate scope
TM_SCOPES = {
    'declaration': 'keyword.declaration.nox',
    'conditional': 'keyword.control.conditional.nox',
    'loop': 'keyword.control.loop.nox',
    'flow': 'keyword.control.flow.nox',
    'operator': 'keyword.operator.wordlike.nox',     # what VS Code's own themes color as keywords
    'import': 'keyword.control.import.nox',
    'literals': 'constant.language.nox',
    'modifiers': 'storage.modifier.nox',
}

# Kate list -> lexicon.json highlight groups
KATE_LISTS = {
    'keywords': ['declaration', 'operator'],
    'control flow': ['conditional', 'loop', 'flow'],
    'modifiers': ['modifiers'],
    'literals': ['literals'],
    'import': ['import'],
}


def groups() -> dict[str, list[str]]:
    """The highlight groups, checking that every keyword is in exactly one."""
    hl = {k: v for k, v in G.HIGHLIGHT.items() if k != 'extra_types'}
    words = [w for v in hl.values() for w in v]
    missing = set(G.KEYWORDS) - set(words)
    unknown = set(words) - set(G.KEYWORDS)
    twice = {w for w in words if words.count(w) > 1}
    if missing or unknown or twice:
        raise SystemExit(f'lexicon.json "highlight": missing {sorted(missing)}, '
                         f'not keywords {sorted(unknown)}, in several groups {sorted(twice)}')
    unmapped = set(hl) - set(TM_SCOPES)
    if unmapped:
        raise SystemExit(f'tools/editors.py: no TextMate scope for highlight groups {sorted(unmapped)}')
    return hl


def type_names() -> list[str]:
    return sorted([t['name'] for t in G.TYPES['integers'] + G.TYPES['floats']] + G.HIGHLIGHT['extra_types'])


def words_regex(words) -> str:
    return r'\b(?:' + '|'.join(sorted(words, key=lambda w: (-len(w), w))) + r')\b'


# ------------------------------------------------------------------ Kate
def render_kate(xml: str) -> str:
    hl = groups()
    lists = {name: sorted(w for g in gs for w in hl[g]) for name, gs in KATE_LISTS.items()}
    lists['types'] = type_names()
    for name, words in lists.items():
        items = ''.join(f'\n         <item>{w}</item>' for w in words)
        block = f'<list name="{name}">{items}\n      </list>'
        pattern = re.compile(rf'<list name="{re.escape(name)}">.*?</list>', re.S)
        if not pattern.search(xml):
            raise SystemExit(f'nox.xml has no <list name="{name}">')
        xml = pattern.sub(lambda _: block, xml)
    # `struct.packed`, `union.tag(u8)`, `proc.callconv(.C)`; `namespace` alone is a type
    ind = '\n            '
    rules = [f'<RegExpr String="(?&lt;=\\b{kind}\\.)\\b(?:{"|".join(words)})\\b" attribute="Modifiers" />'
             for kind, words in G.MODIFIERS.items()]
    rules.append(f'<RegExpr String="(?&lt;=\\bstruct\\.packed\\.)\\b{PACKED_MASK}\\b" attribute="Modifiers" />')
    rules.append('<RegExpr String="\\bnamespace\\b(?!\\s*\\{)" attribute="Type" />')
    gen = re.compile(r'<!-- generated: modifiers -->.*?<!-- end generated -->', re.S)
    if not gen.search(xml):
        raise SystemExit('nox.xml has no "generated: modifiers" block')
    block = '<!-- generated: modifiers -->' + ''.join(ind + r for r in rules) + ind + '<!-- end generated -->'
    return gen.sub(lambda _: block, xml)


# ------------------------------------------------------------------ VS Code
def render_tm(text: str) -> str:
    g = json.loads(text)
    repo = g['repository']
    repo['keywords'] = {'patterns': [
        # `namespace` alone is a type (`proc(m: namespace)`); before `{` it declares one
        {'name': 'support.type.primitive.nox', 'match': r'\bnamespace\b(?!\s*\{)'}] + [
        # `struct.packed`, `union.tag(u8)`, `proc.callconv(.C)`
        {'name': 'storage.modifier.nox', 'match': rf'(?<=\b{kind}\.){words_regex(words)}'}
        for kind, words in G.MODIFIERS.items()] + [
        # `struct.packed.ones_clear(0x1F)`: a register's bits a write of 1 clears
        {'name': 'storage.modifier.nox', 'match': rf'(?<=\bstruct\.packed\.)\b{PACKED_MASK}\b'}] + [
        {'name': TM_SCOPES[name], 'match': words_regex(words)} for name, words in groups().items()]}
    repo['types'] = {'patterns': [
        {'name': 'support.type.primitive.nox', 'match': words_regex(type_names())},
        {'name': 'support.type.primitive.nox', 'match': r'\b[iu][0-9]+\b'},   # u3, i12, ...
    ]}
    simple = ''.join(re.escape(c) for c in G.ESCAPES)
    repo['escape'] = {'patterns': [
        {'name': 'constant.character.escape.nox',
         'match': rf'\\(?:[{simple}]|{G.HEX_ESCAPE.pattern}|{G.UNICODE_ESCAPE.pattern})'},
        {'name': 'invalid.illegal.escape.nox', 'match': r'\\.?'},
    ]}
    return json.dumps(g, indent=4, ensure_ascii=False) + '\n'


def render_words(_text: str) -> str:
    hl = groups()
    words = {
        'keywords': sorted(w for g, ws in hl.items() if g != 'literals' for w in ws),
        'literals': sorted(hl['literals']),
        'types': type_names(),
        'modifiers': G.MODIFIERS,
    }
    return json.dumps(words, indent=4) + '\n'


# ------------------------------------------------------------------ driver
def install():
    """Copies editors/vscode to ~/.vscode/extensions/nox-vscode, and the
    workspace tasks to .vscode/tasks.json unless that file exists."""
    dest = os.path.join(os.path.expanduser('~'), '.vscode', 'extensions', 'nox-vscode')
    shutil.copytree(VSCODE, dest, dirs_exist_ok=True)
    print(f'extension installed into {dest}')
    tasks = os.path.join(ROOT, '.vscode', 'tasks.json')
    if os.path.exists(tasks):
        print(f'{tasks} exists; the Nox tasks are in editors/vscode/workspace-tasks.json')
    else:
        os.makedirs(os.path.dirname(tasks), exist_ok=True)
        shutil.copyfile(os.path.join(VSCODE, 'workspace-tasks.json'), tasks)
        print(f'tasks written to {tasks}')
    print('now run "Developer: Reload Window" in VS Code')


def main() -> int:
    stale = []
    for path, render in ((KATE, render_kate), (TM, render_tm), (WORDS, render_words)):
        current = ''
        if os.path.exists(path):
            with open(path, encoding='utf-8') as f:
                current = f.read()
        updated = render(current)
        if updated == current:
            continue
        if '--check' in sys.argv:
            stale.append(os.path.relpath(path, ROOT))
        else:
            with open(path, 'w', encoding='utf-8', newline='\n') as f:
                f.write(updated)
    if stale:
        print(f'out of date: {", ".join(stale)}; run python tools/editors.py')
        return 1
    if '--install' in sys.argv:
        install()
    return 0


if __name__ == '__main__':
    sys.exit(main())
