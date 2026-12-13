"""Checks the language server (`nox lsp`, compiler/lsp.nox) on the
fixtures of tests/ide/, through its JSON-RPC interface, as an editor uses
it. Positions are 0-based (line, UTF-16 column), as in the LSP.

    python tests/ide/check.py [--nox PATH]     (default: bin/nox)

tests/run.py runs it with the compiler it tests.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import threading
import time
from urllib.parse import quote, unquote, urlparse

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
NOX = os.path.join(ROOT, 'bin', 'nox.exe' if os.name == 'nt' else 'nox')


def path_to_uri(path: str) -> str:
    path = os.path.abspath(path).replace('\\', '/')
    return 'file://' + quote(path if path.startswith('/') else '/' + path, safe='/:')


def uri_to_path(uri: str) -> str:
    path = unquote(urlparse(uri).path)
    if os.name == 'nt' and re.match(r'^/[A-Za-z]:', path):
        path = path[1:]
    return os.path.normpath(path)


class Server:
    """`nox lsp` in a process of its own; messages are read on a thread."""

    def __init__(self, nox: str | list[str]):
        command = [*nox, 'lsp'] if isinstance(nox, list) else [nox, 'lsp']
        self.p = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                  stderr=subprocess.PIPE, cwd=ROOT)
        self.next_id = 0
        self.messages: list = []
        self.cond = threading.Condition()
        threading.Thread(target=self.reader, daemon=True).start()

    def reader(self):
        out = self.p.stdout
        while True:
            head = b''
            while not head.endswith(b'\r\n\r\n'):
                c = out.read(1)
                if not c:
                    with self.cond:
                        self.messages.append(None)
                        self.cond.notify_all()
                    return
                head += c
            n = int(re.search(rb'Content-Length:\s*(\d+)', head, re.I).group(1))
            msg = json.loads(out.read(n).decode('utf-8'))
            with self.cond:
                self.messages.append(msg)
                self.cond.notify_all()

    def send(self, msg: dict):
        msg['jsonrpc'] = '2.0'
        data = json.dumps(msg).encode('utf-8')
        self.p.stdin.write(b'Content-Length: %d\r\n\r\n' % len(data) + data)
        self.p.stdin.flush()

    def wait(self, test, timeout=60):
        """The first message that passes `test`, taken out of those read."""
        deadline = time.monotonic() + timeout
        with self.cond:
            while True:
                for k, m in enumerate(self.messages):
                    if m is None:
                        raise EOFError('nox lsp stopped: ' + self.p.stderr.read().decode(errors='replace')[-2000:])
                    if test(m):
                        return self.messages.pop(k)
                left = deadline - time.monotonic()
                if left <= 0:
                    raise TimeoutError('no answer from nox lsp')
                self.cond.wait(left)

    def request(self, method: str, params):
        self.next_id += 1
        mid = self.next_id
        self.send({'id': mid, 'method': method, 'params': params})
        m = self.wait(lambda m: m.get('id') == mid and 'method' not in m)
        return {'error': m['error']} if 'error' in m else m.get('result')

    def notify(self, method: str, params):
        self.send({'method': method, 'params': params})

    def diagnostics(self, uri: str):
        m = self.wait(lambda m: m.get('method') == 'textDocument/publishDiagnostics' and m['params']['uri'] == uri)
        return m['params']['diagnostics']

    def stop(self) -> int:
        try:
            self.request('shutdown', None)
            self.notify('exit', None)
            return self.p.wait(10)
        except Exception:
            self.p.kill()
            return -1


class Doc:
    """An open document: queries at (line, col), or at a piece of its text."""

    def __init__(self, server: Server, path: str, text: str | None = None):
        self.server = server
        self.path = path
        self.uri = path_to_uri(path)
        self.text = open(path, encoding='utf-8').read() if text is None else text
        self.lines = self.text.split('\n')
        server.notify('textDocument/didOpen', {'textDocument': {'uri': self.uri, 'languageId': 'nox', 'version': 1,
                                                                'text': self.text}})

    def at(self, needle: str, offset: int = 0) -> tuple[int, int]:
        """(line, col) of the first `needle` in the text, plus `offset` columns."""
        for i, text in enumerate(self.lines):
            if needle in text:
                return i, text.index(needle) + offset
        raise AssertionError(needle)

    def ask(self, method: str, line: int | None = None, col: int | None = None, **params):
        params['textDocument'] = {'uri': self.uri}
        if line is not None:
            params['position'] = {'line': line, 'character': col}
        return self.server.request(method, params)

    def definition(self, line, col):
        d = self.ask('textDocument/definition', line, col)
        return d and (os.path.basename(uri_to_path(d['uri'])), d['range']['start']['line'], d['range']['start']['character'])

    def hover(self, line, col):
        h = self.ask('textDocument/hover', line, col)
        return h and h['contents']['value']

    def head(self, line, col):
        h = self.hover(line, col)
        return h and h.split('\n')[0]

    def tokens(self, legend):
        data = self.ask('textDocument/semanticTokens/full')['data']
        out, line, col = [], 0, 0
        for k in range(0, len(data), 5):
            dl, dc, length, kind, mods = data[k:k + 5]
            line, col = line + dl, (col + dc if dl == 0 else dc)
            out.append((line, col, length, legend[kind], mods))
        return out


def main(nox: str | list[str] = NOX) -> list[str]:
    fails: list[str] = []

    def check(what, got, want):
        if got != want:
            fails.append(f'{what}: expected {want!r}, got {got!r}')

    server = Server(nox)
    init = server.request('initialize', {'rootUri': path_to_uri(HERE), 'capabilities': {}})
    legend = init['capabilities']['semanticTokensProvider']['legend']['tokenTypes']
    server.notify('initialized', {})
    try:
        run(server, legend, check)
    finally:
        code = server.stop()
        check('exit code of nox lsp', code, 0)
    return fails


def run(server: Server, legend: list[str], check):
    sample = Doc(server, os.path.join(HERE, 'sample.nox'))
    check('definition of p.x', sample.definition(10, 21), ('sample.nox', 1, 18))   # inside an f-string
    check('definition of p.len2()', sample.definition(10, 35), ('sample.nox', 2, 6))
    check('definition of l mut&.push', sample.definition(12, 12), ('sample.nox', 5, 12))
    check('definition of std.heap (the module itself)', (sample.definition(14, 14) or ['?'])[0], 'heap.nox')
    check('definition of a.vtable (through an alias)', (sample.definition(15, 11) or ['?'])[0], 'mem.nox')
    check('references of field x', len(sample.ask('textDocument/references', 1, 18, context={'includeDeclaration': True})), 5)
    check('highlights of field x', len(sample.ask('textDocument/documentHighlight', 1, 18)), 5)
    check('hover on Point', sample.head(8, 10), '*struct*')
    check('outline', [s['name'] for s in sample.ask('textDocument/documentSymbol')], ['std', 'Point', 'List', 'main'])
    check('completion after p.', [i['label'] for i in sample.ask('textDocument/completion', 10, 21)], ['x', 'y', 'len2'])
    renamed = sample.ask('textDocument/rename', 8, 4, newName='pt')
    check('rename local p', len(renamed.get('changes', {}).get(sample.uri, [])) if renamed else 0, 3)
    check('rename builtin', 'error' in (sample.ask('textDocument/rename', 1, 21, newName='x') or {}), True)
    check('prepare rename of p', sample.ask('textDocument/prepareRename', 8, 4),
          {'start': {'line': 8, 'character': 4}, 'end': {'line': 8, 'character': 5}})

    # a member of an import, `math := import("std.nox").math`, is what the module holds
    imp = Doc(server, os.path.join(HERE, 'imported.nox'),
              'math := import("std.nox").math;\nmain := proc() { _ = math.sqrt(2.0); };\n')
    check('member of an import', imp.ask('textDocument/documentSymbol')[0]['kind'], 3)     # Namespace
    check('through it', (imp.definition(1, 26) or ['?'])[0], 'math.nox')

    # names a file gets from `using std.prelude;`, and what every type has (`u8.is.integer()`)
    pre = Doc(server, os.path.join(HERE, 'prelude_user.nox'),
              'std := import("std.nox");\nusing std.prelude;\nmain := proc() { println(1); _ = u8.is.integer(); };\n')
    check('a prelude name (past the aliases)', (pre.definition(2, 18) or ['?'])[0], 'io.nox')
    check('T.is of every type', (pre.definition(2, 36) or ['?'])[0], 'builtin.nox')
    check('a predicate in T.is', (pre.definition(2, 39) or ['?'])[0], 'builtin.nox')

    # types from the compiler: inferred locals, parameters, fields, constants and statics
    typed = Doc(server, os.path.join(HERE, 'typed.nox'))
    check('hover on inferred local', typed.head(5, 4), '*variable* `q: Point`')
    check('hover on untyped local', typed.head(6, 4), '*variable* `n: i32`')
    check('hover on loop capture', typed.head(7, 47), '*variable* `item: i32`')
    check('hover on a use of a parameter', typed.head(5, 16), '*parameter* `p: Point`')
    check('hover on a field through an inferred type', typed.head(14, 10), '*field* `x: f32`')
    check('hover on a pointer local', typed.head(12, 4), '*variable* `s: *str`')
    check('hover on a constant', typed.head(14, 23), '*constant* `LIMIT: int = 10`')
    check('hover on a static', typed.head(7, 29), '*variable* `count: u32`')
    check('outline kinds', [s['kind'] for s in typed.ask('textDocument/documentSymbol')], [23, 14, 13, 12, 12])

    # what only the compiler knows: past aliases, through generic methods, values known at compile time
    res = Doc(server, os.path.join(HERE, 'resolve.nox'))

    def defn(doc, needle, offset=0):
        d = doc.definition(*doc.at(needle, offset))
        return d and (d[0], d[1] + 1)

    def head(doc, needle, offset=0):
        return doc.head(*doc.at(needle, offset))
    check('definition past an alias', defn(res, 'List2(i32)'), ('list.nox', 18))
    check('definition of a generic method', (defn(res, 'n.add', 2) or ['?'])[0], 'builtin.nox')
    check('definition of a type property', (defn(res, 'T.size + ', 2) or ['?'])[0], 'builtin.nox')
    check('definition of a builtin procedure', (defn(res, 'compile_error') or ['?'])[0], 'builtin.nox')
    check('definition of a primitive type', (defn(res, 'u32') or ['?'])[0], 'builtin.nox')
    check('hover on a string constant', head(res, 'GREETING} '), '*constant* `GREETING: str = "hello"`')
    check('hover on a computed constant', head(res, 'DEBUG}'), '*constant* `DEBUG: bool = true`')
    check('hover on a property with its value', head(res, 'i32.max', 4),
          f'*property* `max: i32 = 2147483647` — builtin.nox:{(defn(res, "i32.max", 4) or ["?", "?"])[1]}')
    check('hover on a variant', head(res, 's.circle', 2), '*variant* `.circle: f32`')

    # a generic the compiler never instantiated: the members of every type
    gen = Doc(server, os.path.join(HERE, 'generic.nox'))
    check('T.size in a generic', (defn(gen, 'T.size', 2) or ['?'])[0], 'builtin.nox')
    check('hover on T.size', (head(gen, 'T.size', 2) or '').split(' — ')[0], '*property* `size: int`')
    check('T.zero from a with block', defn(gen, 'T.zero()', 2), ('generic.nox', 5))
    check('completion after T.', 'size' in [i['label'] for i in gen.ask('textDocument/completion', *gen.at('T.size', 2))], True)

    # diagnostics: every error, and none that only follows from another
    for name, want in [('errors.nox', [6, 9, 11, 20, 23]), ('syntax.nox', [5, 11, 13, 14])]:
        doc = Doc(server, os.path.join(HERE, name))
        got = [d['range']['start']['line'] + 1 for d in server.diagnostics(doc.uri) if d['severity'] == 1]
        check(f'error lines of {name}', got, want)

    # semantic tokens: every kind is in the VS Code extension's legend (a missing one is dropped),
    # `noalias p` and copies of parameters (`x := p`) are classified as written
    js = open(os.path.join(ROOT, 'editors', 'vscode', 'extension.js'), encoding='utf-8').read()
    ext = re.findall(r"'(\w+)'", re.search(r'TOKEN_TYPES = \[(.*?)\]', js, re.S).group(1))
    check("the extension's legend is the server's", ext, legend)
    toks = Doc(server, os.path.join(HERE, 'tokens.nox'),
               'f := proc(noalias a: *mut []u8, b: i32) -> i32 { x := b; return x; };\n').tokens(legend)
    check('semantic tokens of f', [(t[1], t[3]) for t in toks],
          [(0, 'function'), (18, 'parameter'), (28, 'type'), (32, 'parameter'), (35, 'type'), (43, 'type'),
           (49, 'variable'), (54, 'parameter')])
    # the receiver (first parameter of a method, of type Self or a pointer to it), and `import` as a builtin
    toks = Doc(server, os.path.join(HERE, 'receiver.nox'),
               'm := import("std.nox");\nP := struct { x: i32 };\n'
               'P.get := proc(p: *Self, n: i32) -> i32 { return p*.x + n; };\n').tokens(legend)
    check('receiver tokens', [(t[0], t[1], t[3]) for t in toks if t[3].endswith('arameter')],
          [(2, 14, 'selfParameter'), (2, 24, 'parameter'), (2, 48, 'selfParameter'), (2, 55, 'parameter')])
    check('import is a builtin', [(t[3], t[4]) for t in toks if t[:2] == (0, 5)], [('function', 2)])   # defaultLibrary

    # signature help, quick fixes, call hierarchy, code lenses, workspace symbols
    lsp = Doc(server, os.path.join(HERE, 'lsp.nox'))

    def signature(needle, offset):
        r = lsp.ask('textDocument/signatureHelp', *lsp.at(needle, offset))
        return r and (r['signatures'][0]['label'], r['activeParameter'])
    check('signature of a call', signature('take(p&, h', 5), ('take(p: *P, scale: i32) -> i32', 0))
    check('second argument', signature('take(p&, h', 9), ('take(p: *P, scale: i32) -> i32', 1))
    check('a method call drops the receiver', signature('bump(3', 5), ('bump(amount: i32)', 0))
    check('a call through the type keeps it', (signature('P.bump(p', 7) or ['?'])[0], 'bump(self: *mut Self, amount: i32)')
    diags = server.diagnostics(lsp.uri)

    def fixed(line_needle):
        for d in diags:
            line = d['range']['start']['line']
            if line_needle in lsp.lines[line]:
                acts = lsp.ask('textDocument/codeAction', range=d['range'], context={'diagnostics': [d]})
                if not acts:
                    return None
                e = acts[0]['edit']['changes'][lsp.uri][0]
                text = lsp.lines[line]
                a, b = e['range']['start']['character'], e['range']['end']['character']
                return (text[:a] + e['newText'] + text[b:]).strip()
        return 'no error'
    check('fix: take the address', fixed('take(p, 1)'), '_ = take(p&, 1);')
    check('fix: dereference', fixed('q.x'), '_ = q*.x;')
    check('fix: dereference twice', fixed('qq.x'), '_ = qq**.x;')
    check('fix: dereference once more', fixed('qq*.x'), '_ = qq**.x;')
    check('fix: mutable receiver', fixed('p.bump(2)'), 'p mut&.bump(2);')
    check('fix: unused name', fixed('unused :='), '_unused := 1;')
    item = lsp.ask('textDocument/prepareCallHierarchy', *lsp.at('take :='))
    callers = server.request('callHierarchy/incomingCalls', {'item': item[0]}) if item else []
    check('callers of take', sorted(c['from']['name'] for c in callers), ['helper', 'main'])
    main_item = lsp.ask('textDocument/prepareCallHierarchy', *lsp.at('main :='))
    callees = server.request('callHierarchy/outgoingCalls', {'item': main_item[0]}) if main_item else []
    check('calls made by main', sorted(c['to']['name'] for c in callees), ['P.bump', 'helper', 'take'])
    check('code lenses', [l['command']['title'] for l in lsp.ask('textDocument/codeLens')],
          ['▶ Run', 'Debug', '▶ Run all tests', '▶ Run test'])
    syms = server.request('workspace/symbol', {'query': 'bump'})
    check('workspace symbol', [s['name'] for s in syms if s['location']['uri'] == lsp.uri], ['P.bump'])
    formatted = Doc(server, os.path.join(HERE, 'unformatted.nox'), 'main := proc() {\nx := 1;\n_ = x;\n};\n')
    edits = formatted.ask('textDocument/formatting', options={'tabSize': 4, 'insertSpaces': True})
    check('formatting', edits and edits[0]['newText'], 'main := proc() {\n    x := 1;\n    _ = x;\n};\n')


if __name__ == '__main__':
    args = sys.argv[1:]
    problems = main(args[args.index('--nox') + 1] if '--nox' in args else NOX)
    print('\n'.join(problems) or 'ok')
    sys.exit(1 if problems else 0)
