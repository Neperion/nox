// Nox for VS Code. Everything about the code (errors as you type, semantic
// highlighting, go to definition, references, hover, outline, completion,
// rename, formatting, signature help, quick fixes, workspace symbols, call
// hierarchy, Run/Test code lenses) comes from the Nox language server,
// `nox lsp` (compiler/lsp.nox), which any editor with an LSP client can
// use. This file is a small LSP client for it, with no dependencies,
// plus the Run/Test/Debug commands and ```nox blocks in the Markdown preview.
'use strict';
const vscode = require('vscode');
const cp = require('child_process');
const fs = require('fs');
const os = require('os');
const path = require('path');

// The legend must list what compiler/lsp.nox's TOKEN_TYPES and TOKEN_MODIFIERS
// list, in the same order (tests/ide/check.nox checks it).
const TOKEN_TYPES = ['namespace', 'type', 'struct', 'enum', 'typeParameter', 'function', 'method',
    'property', 'enumMember', 'variable', 'parameter', 'selfParameter', 'modifier'];
const TOKEN_MODIFIERS = ['declaration', 'defaultLibrary', 'readonly'];
const legend = new vscode.SemanticTokensLegend(TOKEN_TYPES, TOKEN_MODIFIERS);

const output = vscode.window.createOutputChannel('Nox');
const config = () => vscode.workspace.getConfiguration('nox');

const EXE = process.platform === 'win32' ? '.exe' : '';
// The command that builds bin/nox in a checkout (bootstrap/README.md).
const BUILD_COMMAND = process.platform === 'win32' ? 'bootstrap\\build.cmd' : 'sh bootstrap/build.sh';

// The Nox folder (the compiler's checkout) a document belongs to: the
// `nox.root` setting, or the first folder above the document (or a
// workspace folder) with a built compiler (bin/nox) or its source
// (compiler/nox.nox). Without one, `nox` on the PATH serves from the
// document's workspace folder.
function noxRoot(uri) {
    const configured = config().get('root');
    if (configured) return configured;
    const starts = [...(uri && uri.scheme === 'file' ? [path.dirname(uri.fsPath)] : []),
        ...(vscode.workspace.workspaceFolders || []).map(f => f.uri.fsPath)];
    for (let dir of starts) {
        for (;;) {
            if (fs.existsSync(path.join(dir, 'bin', 'nox' + EXE)) ||
                fs.existsSync(path.join(dir, 'compiler', 'nox.nox'))) return dir;
            const up = path.dirname(dir);
            if (up === dir) break;
            dir = up;
        }
    }
    const folder = uri && vscode.workspace.getWorkspaceFolder(uri);
    return folder ? folder.uri.fsPath : (starts[0] || null);
}

// The compiler: the `nox.path` setting, else the Nox folder's bin/nox, else
// `nox` on the PATH, else where the installers put it (dist/README.md).
function noxExe(root) {
    const configured = config().get('path');
    if (configured) return configured;
    const built = root && path.join(root, 'bin', 'nox' + EXE);
    if (built && fs.existsSync(built)) return built;
    const dirs = (process.env.PATH || process.env.Path || '').split(path.delimiter).filter(d => d);
    if (dirs.some(d => fs.existsSync(path.join(d, 'nox' + EXE)))) return 'nox';
    const installed = process.platform === 'win32'
        ? path.join(process.env.LOCALAPPDATA || '', 'Programs', 'Nox', 'bin', 'nox.exe')
        : '/usr/local/nox/bin/nox';
    return fs.existsSync(installed) ? installed : 'nox';
}

// A checkout whose compiler isn't built yet: say how to build it.
function notBuilt(root) {
    return !config().get('path') && root && !fs.existsSync(path.join(root, 'bin', 'nox' + EXE)) &&
        fs.existsSync(path.join(root, 'compiler', 'nox.nox'));
}

// ------------------------------------------------------------ the LSP client

// One `nox lsp` process per Nox folder (usually one).
class Server {
    constructor(root) {
        this.root = root;
        this.nextId = 1;
        this.waiting = new Map();          // id -> {resolve, reject}
        this.buffer = Buffer.alloc(0);
        this.open = new Map();             // uri of each document it was told about -> the version it has
        this.can = {};                     // the server's capabilities
        this.changed = new Map();          // uri of each file changed on disk it isn't told of yet -> how
        this.restarts = 0;
        this.ready = this.start();
    }

    start() {
        const exe = noxExe(this.root);
        this.failed = false;
        this.child = cp.spawn(exe, ['lsp'], { cwd: this.root });
        this.child.on('error', err => {
            // No process (not found, not runnable): no 'exit' follows, so
            // answer what waits (the `initialize` request too, or `ready`
            // never settles and every hover says "Loading..." for good).
            this.failed = true;
            for (const w of this.waiting.values()) w.resolve(null);
            this.waiting.clear();
            output.appendLine(`nox lsp: cannot run "${exe}": ${err.message}`);
            const fix = 'Set nox.path';
            vscode.window.showWarningMessage(notBuilt(this.root)
                ? `Nox: the compiler isn't built yet: run "${BUILD_COMMAND}" in ${this.root}, then "Nox: Restart Language Server".`
                : `Nox: cannot run "${exe}" for the language server: put nox on the PATH, or set nox.path to the compiler.`, fix)
                .then(choice => {
                    if (choice === fix) vscode.commands.executeCommand('workbench.action.openSettings', 'nox.path');
                });
        });
        this.child.stdin.on('error', () => { });     // a server gone: `exit` says so
        this.child.stdout.on('data', chunk => this.receive(chunk));
        this.child.stderr.on('data', chunk => output.append(chunk.toString()));
        this.child.on('exit', code => this.exited(code));
        const folders = (vscode.workspace.workspaceFolders || []).map(f => ({ uri: f.uri.toString(), name: f.name }));
        return this.request('initialize', {
            processId: process.pid, rootUri: vscode.Uri.file(this.root).toString(),
            workspaceFolders: folders.length ? folders : null,
            capabilities: { workspace: { semanticTokens: { refreshSupport: true } } },
        }).then(r => {
            this.can = (r && r.capabilities) || {};
            this.notify('initialized', {});
            this.open.clear();
            vscode.workspace.textDocuments.forEach(doc => this.didOpen(doc));
        });
    }

    exited(code) {
        for (const w of this.waiting.values()) w.resolve(null);
        this.waiting.clear();
        if (this.stopping || this.failed) return;
        output.appendLine(`nox lsp exited (${code})`);
        if (this.restarts++ < 5) this.ready = this.start();
        else this.failed = true;          // requests get no answer from here on: none waits for one
    }

    stop() {
        this.stopping = true;
        try { this.request('shutdown', null).then(() => this.notify('exit', null)); } catch { }
        setTimeout(() => { try { this.child.kill(); } catch { } }, 1000);
    }

    write(msg) {
        if (this.failed) return;
        msg.jsonrpc = '2.0';
        const body = Buffer.from(JSON.stringify(msg), 'utf8');
        try {
            this.child.stdin.write(`Content-Length: ${body.length}\r\n\r\n`);
            this.child.stdin.write(body);
        } catch { }
    }

    notify(method, params) { this.write({ method, params }); }

    request(method, params, cancel) {
        if (this.failed) return Promise.resolve(null);
        const id = this.nextId++;
        return new Promise((resolve, reject) => {
            this.waiting.set(id, { resolve, reject });
            this.write({ id, method, params });
            if (cancel) cancel.onCancellationRequested(() => this.notify('$/cancelRequest', { id }));
        });
    }

    receive(chunk) {
        this.buffer = Buffer.concat([this.buffer, chunk]);
        for (;;) {
            const head = this.buffer.indexOf('\r\n\r\n');
            if (head < 0) return;
            const m = /Content-Length: *(\d+)/i.exec(this.buffer.slice(0, head).toString('ascii'));
            const length = m ? Number(m[1]) : 0;
            if (this.buffer.length < head + 4 + length) return;
            const body = this.buffer.slice(head + 4, head + 4 + length).toString('utf8');
            this.buffer = this.buffer.slice(head + 4 + length);
            let msg;
            try { msg = JSON.parse(body); } catch { continue; }
            this.handle(msg);
        }
    }

    handle(msg) {
        if (msg.id !== undefined && !msg.method) {
            const w = this.waiting.get(msg.id);
            if (!w) return;
            this.waiting.delete(msg.id);
            if (msg.error) w.reject(new Error(msg.error.message));
            else w.resolve(msg.result);
            return;
        }
        if (msg.method === 'textDocument/publishDiagnostics') publishDiagnostics(msg.params);
        else if (msg.method === 'workspace/semanticTokens/refresh') colors.fire();
        else if (msg.method === 'window/logMessage' || msg.method === 'window/showMessage') output.appendLine(msg.params.message);
        if (msg.id !== undefined) this.write({ id: msg.id, result: null });   // requests to us: nothing to say
    }

    // ---- documents
    didOpen(doc) {
        if (!isNox(doc) || noxRoot(doc.uri) !== this.root) return;
        const uri = doc.uri.toString();
        if (this.open.has(uri)) return;
        this.open.set(uri, doc.version);
        this.notify('textDocument/didOpen', {
            textDocument: { uri, languageId: 'nox', version: doc.version, text: doc.getText() },
        });
    }

    // `changes` made version `version` of the document: only they are sent,
    // where the server can take that and has the version before.
    didChange(doc, version, changes) {
        const uri = doc.uri.toString();
        const has = this.open.get(uri);
        if (has === undefined) return this.didOpen(doc);
        if (version <= has) return;        // opened, or sent whole, after them
        const sync = this.can.textDocumentSync;
        if (sync && sync.change === 2 && version === has + 1) {
            this.open.set(uri, version);
            this.notify('textDocument/didChange', {
                textDocument: { uri, version },
                contentChanges: changes.map(c => ({ range: fromRange(c.range), text: c.text })),
            });
        } else {
            this.open.set(uri, doc.version);
            this.notify('textDocument/didChange', {
                textDocument: { uri, version: doc.version }, contentChanges: [{ text: doc.getText() }],
            });
        }
    }

    didSave(doc) {
        if (this.open.has(doc.uri.toString())) this.notify('textDocument/didSave', { textDocument: { uri: doc.uri.toString() } });
    }

    // Files changed on disk, those of one moment (a `git checkout`) together.
    fileChanged(uri, type) {
        if (!this.changed.size) {
            setTimeout(() => this.ready.then(() => {
                const changes = [...this.changed].map(([uri, type]) => ({ uri, type }));
                this.changed.clear();
                this.notify('workspace/didChangeWatchedFiles', { changes });
            }), 50);
        }
        this.changed.set(uri.toString(), type);
    }

    didClose(doc) {
        const uri = doc.uri.toString();
        if (!this.open.delete(uri)) return;
        this.notify('textDocument/didClose', { textDocument: { uri } });
    }
}

const isNox = doc => doc.languageId === 'nox' && doc.uri.scheme === 'file';
const servers = new Map();     // root -> Server
const colors = new vscode.EventEmitter();      // the server's may be others now

function serverFor(uri) {
    const root = noxRoot(uri);
    if (!root) return null;
    let s = servers.get(root);
    if (!s) {
        s = new Server(root);
        servers.set(root, s);
    }
    return s;
}

// A request about a document: null when there is no server for it.
async function ask(doc, method, params, cancel) {
    const s = serverFor(doc.uri);
    if (!s) return null;
    await s.ready;
    s.didOpen(doc);
    return s.request(method, Object.assign({ textDocument: { uri: doc.uri.toString() } }, params), cancel);
}

// ------------------------------------------------------------ conversions

const diagnostics = vscode.languages.createDiagnosticCollection('nox');
const lastDiagnostics = new Map();    // uri -> the server's diagnostics (for code actions)

const toRange = r => new vscode.Range(r.start.line, r.start.character, r.end.line, r.end.character);
const fromRange = r => ({ start: { line: r.start.line, character: r.start.character },
    end: { line: r.end.line, character: r.end.character } });
const toPosition = p => ({ line: p.line, character: p.character });
const toLocation = l => new vscode.Location(vscode.Uri.parse(l.uri), toRange(l.range));
// LSP's symbol and completion kinds are VS Code's plus one
const symbolKind = k => (k || 13) - 1;

function publishDiagnostics(params) {
    const uri = vscode.Uri.parse(params.uri);
    if (!config().get('diagnostics')) return diagnostics.delete(uri);
    lastDiagnostics.set(uri.toString(), params.diagnostics);
    diagnostics.set(uri, params.diagnostics.map(d => {
        const diag = new vscode.Diagnostic(toRange(d.range), d.message,
            d.severity === 2 ? vscode.DiagnosticSeverity.Warning : vscode.DiagnosticSeverity.Error);
        diag.source = 'nox';
        return diag;
    }));
}

function toEdit(we) {
    const edit = new vscode.WorkspaceEdit();
    for (const [uri, edits] of Object.entries((we && we.changes) || {})) {
        for (const e of edits) edit.replace(vscode.Uri.parse(uri), toRange(e.range), e.newText);
    }
    return edit;
}

function toCallItem(i) {
    const item = new vscode.CallHierarchyItem(symbolKind(i.kind), i.name, i.detail || '', vscode.Uri.parse(i.uri),
        toRange(i.range), toRange(i.selectionRange));
    item.lsp = i;
    return item;
}

// ------------------------------------------------------------ providers

const pos = p => ({ position: toPosition(p) });

const providers = {
    semanticTokens: {
        async provideDocumentSemanticTokens(doc, cancel) {
            const r = await ask(doc, 'textDocument/semanticTokens/full', {}, cancel);
            return new vscode.SemanticTokens(new Uint32Array((r && r.data) || []), r ? r.resultId : undefined);
        },
        // What changed since the colors called `had` (VS Code asks for it
        // when those had a `resultId`).
        async provideDocumentSemanticTokensEdits(doc, had, cancel) {
            const r = await ask(doc, 'textDocument/semanticTokens/full/delta', { previousResultId: had }, cancel);
            if (!r || !r.edits) return new vscode.SemanticTokens(new Uint32Array((r && r.data) || []), r ? r.resultId : undefined);
            return new vscode.SemanticTokensEdits(
                r.edits.map(e => new vscode.SemanticTokensEdit(e.start, e.deleteCount, new Uint32Array(e.data || []))), r.resultId);
        },
    },
    definition: {
        async provideDefinition(doc, p, cancel) {
            const l = await ask(doc, 'textDocument/definition', pos(p), cancel);
            return l ? toLocation(l) : null;
        },
    },
    references: {
        async provideReferences(doc, p, context, cancel) {
            return ((await ask(doc, 'textDocument/references', pos(p), cancel)) || []).map(toLocation);
        },
    },
    highlights: {
        async provideDocumentHighlights(doc, p, cancel) {
            return ((await ask(doc, 'textDocument/documentHighlight', pos(p), cancel)) || [])
                .map(h => new vscode.DocumentHighlight(toRange(h.range)));
        },
    },
    hover: {
        async provideHover(doc, p, cancel) {
            const h = await ask(doc, 'textDocument/hover', pos(p), cancel);
            return h ? new vscode.Hover(new vscode.MarkdownString(h.contents.value)) : null;
        },
    },
    symbols: {
        async provideDocumentSymbols(doc, cancel) {
            const make = s => {
                const sym = new vscode.DocumentSymbol(s.name, '', symbolKind(s.kind), toRange(s.range), toRange(s.selectionRange));
                sym.children = (s.children || []).map(make);
                return sym;
            };
            return ((await ask(doc, 'textDocument/documentSymbol', {}, cancel)) || []).map(make);
        },
    },
    completion: {
        async provideCompletionItems(doc, p, cancel) {
            return ((await ask(doc, 'textDocument/completion', pos(p), cancel)) || []).map(i => {
                const item = new vscode.CompletionItem(i.label, (i.kind || 1) - 1);
                if (i.detail) item.detail = i.detail;
                return item;
            });
        },
    },
    rename: {
        async prepareRename(doc, p, cancel) {
            const r = await ask(doc, 'textDocument/prepareRename', pos(p), cancel);
            if (!r) throw new Error('Nox: nothing to rename here');
            return toRange(r);
        },
        async provideRenameEdits(doc, p, newName, cancel) {
            return toEdit(await ask(doc, 'textDocument/rename', Object.assign(pos(p), { newName }), cancel));
        },
    },
    formatting: {
        async provideDocumentFormattingEdits(doc, options, cancel) {
            return ((await ask(doc, 'textDocument/formatting', { options: {} }, cancel)) || [])
                .map(e => vscode.TextEdit.replace(toRange(e.range), e.newText));
        },
    },
    signatureHelp: {
        async provideSignatureHelp(doc, p, cancel) {
            const r = await ask(doc, 'textDocument/signatureHelp', pos(p), cancel);
            if (!r || !r.signatures.length) return null;
            const help = new vscode.SignatureHelp();
            help.signatures = r.signatures.map(s => {
                const info = new vscode.SignatureInformation(s.label,
                    s.documentation ? new vscode.MarkdownString(s.documentation.value) : undefined);
                info.parameters = s.parameters.map(q => new vscode.ParameterInformation(q.label));
                return info;
            });
            help.activeSignature = r.activeSignature || 0;
            help.activeParameter = r.activeParameter || 0;
            return help;
        },
    },
    codeActions: {
        async provideCodeActions(doc, range, context, cancel) {
            const known = lastDiagnostics.get(doc.uri.toString()) || [];
            const wanted = known.filter(d => context.diagnostics.some(c =>
                c.message === d.message && c.range.isEqual(toRange(d.range))));
            if (!wanted.length) return [];
            const actions = (await ask(doc, 'textDocument/codeAction',
                { range: fromRange(range), context: { diagnostics: wanted } }, cancel)) || [];
            return actions.map(a => {
                const action = new vscode.CodeAction(a.title, vscode.CodeActionKind.QuickFix);
                action.edit = toEdit(a.edit);
                action.isPreferred = !!a.isPreferred;
                action.diagnostics = context.diagnostics.filter(c =>
                    (a.diagnostics || []).some(d => c.message === d.message && c.range.isEqual(toRange(d.range))));
                return action;
            });
        },
    },
    workspaceSymbols: {
        async provideWorkspaceSymbols(query, cancel) {
            const s = serverFor(vscode.window.activeTextEditor && vscode.window.activeTextEditor.document.uri);
            if (!s) return [];
            await s.ready;
            return ((await s.request('workspace/symbol', { query }, cancel)) || []).map(x =>
                new vscode.SymbolInformation(x.name, symbolKind(x.kind), x.containerName || '', toLocation(x.location)));
        },
    },
    callHierarchy: {
        async prepareCallHierarchy(doc, p, cancel) {
            const items = await ask(doc, 'textDocument/prepareCallHierarchy', pos(p), cancel);
            return (items || []).map(toCallItem);
        },
        async provideCallHierarchyIncomingCalls(item, cancel) {
            const s = serverFor(item.uri);
            if (!s || !item.lsp) return [];
            return ((await s.request('callHierarchy/incomingCalls', { item: item.lsp }, cancel)) || []).map(c =>
                new vscode.CallHierarchyIncomingCall(toCallItem(c.from), c.fromRanges.map(toRange)));
        },
        async provideCallHierarchyOutgoingCalls(item, cancel) {
            const s = serverFor(item.uri);
            if (!s || !item.lsp) return [];
            return ((await s.request('callHierarchy/outgoingCalls', { item: item.lsp }, cancel)) || []).map(c =>
                new vscode.CallHierarchyOutgoingCall(toCallItem(c.to), c.fromRanges.map(toRange)));
        },
    },
    codeLens: {
        onDidChangeCodeLenses: undefined,
        async provideCodeLenses(doc, cancel) {
            if (!config().get('codeLens')) return [];
            return ((await ask(doc, 'textDocument/codeLens', {}, cancel)) || []).map(l =>
                new vscode.CodeLens(toRange(l.range), l.command));
        },
    },
};

// ------------------------------------------------------------ Run, Test, Debug

// Runs `nox ARGS` as a VS Code task (its output in the terminal panel).
function runNoxTask(name, file, args) {
    const root = noxRoot(vscode.Uri.file(file)) || path.dirname(file);
    if (notBuilt(root)) {
        return vscode.window.showErrorMessage(`Nox: the compiler isn't built yet: run "${BUILD_COMMAND}" in ${root}.`);
    }
    const folder = vscode.workspace.getWorkspaceFolder(vscode.Uri.file(file)) || vscode.TaskScope.Workspace;
    const task = new vscode.Task({ type: 'nox', task: name }, folder, name, 'nox',
        new vscode.ProcessExecution(noxExe(root), args, { cwd: root }), ['$nox']);
    task.presentationOptions = { reveal: vscode.TaskRevealKind.Always, clear: true };
    return vscode.tasks.executeTask(task);
}

const fileOf = arg => arg ? vscode.Uri.parse(String(arg)).fsPath
    : vscode.window.activeTextEditor && vscode.window.activeTextEditor.document.uri.fsPath;

async function saveFirst(file) {
    const doc = vscode.workspace.textDocuments.find(d => d.uri.fsPath === file);
    if (doc && doc.isDirty) await doc.save();
}

async function runCommand(arg) {
    const file = fileOf(arg);
    if (!file) return;
    await saveFirst(file);
    return runNoxTask(`run ${path.basename(file)}`, file, ['run', file]);
}

async function testCommand(arg, name) {
    const file = fileOf(arg);
    if (!file) return;
    await saveFirst(file);
    return runNoxTask(name ? `test ${name}` : `test ${path.basename(file)}`, file,
        ['test', file, ...(name ? ['--filter', name] : [])]);
}

// Builds the program in debug mode (the C carries `#line`s pointing at the
// Nox source) and starts gdb on it through the C/C++ extension (cppdbg), so
// breakpoints and stepping are in the .nox files.
async function debugCommand(arg) {
    const file = fileOf(arg);
    if (!file) return;
    await saveFirst(file);
    const root = noxRoot(vscode.Uri.file(file)) || path.dirname(file);
    if (notBuilt(root)) {
        return vscode.window.showErrorMessage(`Nox: the compiler isn't built yet: run "${BUILD_COMMAND}" in ${root}.`);
    }
    if (!vscode.extensions.getExtension('ms-vscode.cpptools')) {
        return vscode.window.showErrorMessage('Nox: debugging uses the C/C++ extension (ms-vscode.cpptools) ' +
            'and gdb. Install the extension, then try again.');
    }
    const dir = path.join(os.tmpdir(), 'nox-debug');
    fs.mkdirSync(dir, { recursive: true });
    const exe = path.join(dir, path.basename(file, '.nox') + (process.platform === 'win32' ? '.exe' : ''));
    output.appendLine(`building ${file} for debugging`);
    const ok = await new Promise(resolve => {
        cp.execFile(noxExe(root), ['build', file, '-O', 'debug', '-o', exe], { cwd: root, maxBuffer: 32 * 1024 * 1024 },
            (err, stdout, stderr) => {
                if (stdout) output.append(stdout);
                if (stderr) output.append(stderr);
                resolve(!err);
            });
    });
    if (!ok) {
        output.show(true);
        return vscode.window.showErrorMessage('Nox: the build failed (see the Nox output).');
    }
    const folder = vscode.workspace.getWorkspaceFolder(vscode.Uri.file(file));
    const gdb = config().get('gdb');
    // lib/gdb/nox-gdb.py: values as Nox shows them (strings, slices,
    // optionals, unions) and Nox names in the call stack. A Linux debug
    // build asks gdb to load it, which the safe path allows; elsewhere it
    // is loaded by hand.
    const script = path.join(root, 'lib', 'gdb', 'nox-gdb.py').replace(/\\/g, '/');
    const printers = !fs.existsSync(script) ? [] : [
        { text: `add-auto-load-safe-path ${script}`, ignoreFailures: true },
        ...(process.platform === 'linux' ? [] : [{ text: `source ${script}`, ignoreFailures: true }]),
    ];
    return vscode.debug.startDebugging(folder, {
        type: 'cppdbg', request: 'launch', name: `Debug ${path.basename(file)}`,
        program: exe, args: [], cwd: path.dirname(file), MIMode: 'gdb', externalConsole: false,
        ...(gdb ? { miDebuggerPath: gdb } : {}),
        setupCommands: [
            { text: '-enable-pretty-printing', ignoreFailures: true },
            { text: '-enable-frame-filters', ignoreFailures: true },
            ...printers,
        ],
    });
}

// ------------------------------------------------------------ Markdown preview

// The preview doesn't use TextMate grammars: it highlights code blocks
// itself. This highlighter produces the same `hljs-*` classes, so preview
// themes color Nox like any other language. Word lists come from
// syntaxes/nox.words.json (generated from the compiler's grammar).
const WORDS = JSON.parse(fs.readFileSync(path.join(__dirname, 'syntaxes', 'nox.words.json'), 'utf8'));
const KEYWORDS = new Set(WORDS.keywords);
const LITERALS = new Set(WORDS.literals);
const TYPES = new Set(WORDS.types);

const RULES = [
    ['comment', /\/\/.*/y],
    ['fstring', /f"/y],
    ['string', /"(?:[^"\\]|\\.)*"?/y],
    ['string', /'(?:[^'\\]|\\.)*'?/y],
    ['string', /`(?:[^`]|``)*`?/y],
    ['bullet', /@@"[^"]*"?|@[A-Za-z_]\w*/y],                 // labels: gold in the preview's dark theme
    ['plain', /@"[^"]*"?/y],                                   // @"any identifier"
    ['number', /0x[0-9A-Fa-f_]+(?:\.[0-9A-Fa-f_]+)?(?:[pP][+-]?\d+)?|0o[0-7_]+|0b[01_]+|\d[\d_]*(?:\.\d[\d_]*)?(?:[eE][+-]?\d+)?/y],
    ['symbol', /(?<![\w)\]}"'`*&?.])\.[A-Za-z_]\w*/y],       // .variant
    ['word', /[A-Za-z_]\w*/y],
];

// `struct.packed`, `union.tag(T)`, `proc.callconv(...)` (grammar/lexicon.json),
// and `struct.packed.ones_clear(mask)`
function isModifier(code, i, word) {
    const before = code.slice(Math.max(0, i - 16), i);
    if (word === 'ones_clear') return /\bstruct\.packed\.$/.test(before);
    const m = /\b(\w+)\.$/.exec(before);
    return !!m && (WORDS.modifiers[m[1]] || []).includes(word);
}

const escapeHtml = s => s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');

// The end of the `{...}` entry of an f-string starting at `i` (just after
// its `{`): the matching `}`, skipping nested braces and strings.
function entryEnd(code, i) {
    let depth = 0;
    while (i < code.length && code[i] !== '\n') {
        const c = code[i];
        if (c === '"' || c === "'") {
            for (i++; i < code.length && code[i] !== c && code[i] !== '\n'; i++) if (code[i] === '\\') i++;
        } else if (c === '{') depth++;
        else if (c === '}') { if (depth === 0) return i; depth--; }
        i++;
    }
    return i;
}

// An f-string from `i` (at the `f`): its text as a string, each `{expr#spec}`
// entry highlighted as code. Returns [html, end].
function formatString(code, i) {
    let out = '', text = '';
    const str = () => { if (text) out += `<span class="hljs-string">${escapeHtml(text)}</span>`; text = ''; };
    text = 'f"';
    i += 2;
    while (i < code.length && code[i] !== '\n') {
        const c = code[i];
        if (c === '\\') { text += code.slice(i, i + 2); i += 2; continue; }
        if (c === '"') { text += c; i++; break; }
        if (c !== '{') { text += c; i++; continue; }
        str();
        const end = entryEnd(code, i + 1);
        let body = code.slice(i + 1, end), spec = '', debug = '';
        const hash = body.search(/#[^"']*$/);              // `#spec` after the expression
        if (hash >= 0) { spec = body.slice(hash); body = body.slice(0, hash); }
        const eq = body.match(/=\s*$/);                     // `{x = }`
        if (eq && !/[=!<>]=\s*$/.test(body)) { debug = eq[0]; body = body.slice(0, eq.index); }
        out += '<span class="hljs-subst">{' + highlightNox(body) + escapeHtml(debug) +
            (spec ? `<span class="hljs-meta">${escapeHtml(spec)}</span>` : '') +
            (code[end] === '}' ? '}' : '') + '</span>';
        i = end + 1;
    }
    str();
    return [out, i];
}

function highlightNox(code) {
    let out = '', i = 0, plain = '';
    const flush = () => { out += escapeHtml(plain); plain = ''; };
    const span = (cls, text) => { flush(); out += `<span class="hljs-${cls}">${escapeHtml(text)}</span>`; };
    const declared = new Set();
    for (const m of code.matchAll(/\b([A-Za-z_]\w*)\s*:=\s*(?:struct|union)\b/g)) declared.add(m[1]);
    for (const m of code.matchAll(/\b([A-Za-z_]\w*)\s*:=\s*proc\b[^\n]*->\s*type\b/g)) declared.add(m[1]);
    while (i < code.length) {
        let matched = false;
        for (const [kind, re] of RULES) {
            re.lastIndex = i;
            const m = re.exec(code);
            if (!m || m[0].length === 0) continue;
            const text = m[0];
            if (kind === 'fstring') {
                flush();
                const [html, end] = formatString(code, i);
                out += html;
                i = end;
                matched = true;
                break;
            }
            if (kind === 'plain') plain += text;
            else if (kind !== 'word') span(kind, text);
            else if (text === 'namespace' && !/^\s*\{/.test(code.slice(i + text.length))) span('type', text);
            else if (isModifier(code, i, text)) span('keyword', text);      // struct.packed
            else if (KEYWORDS.has(text)) span('keyword', text);
            else if (LITERALS.has(text)) span('literal', text);
            else if (TYPES.has(text) || declared.has(text)) span('type', text);
            else if (/^\s*:=\s*proc\b/.test(code.slice(i + text.length))) span('title function_', text);
            else if (/^\s*\(/.test(code.slice(i + text.length))) span('title function_', text);
            else plain += text;
            i += text.length;
            matched = true;
            break;
        }
        if (!matched) plain += code[i++];
    }
    flush();
    return out;
}

function extendMarkdownIt(md) {
    const original = md.options.highlight;
    md.options.highlight = (code, lang, attrs) => {
        if (lang && lang.toLowerCase() === 'nox') return `<div>${highlightNox(code)}</div>`;
        return original ? original(code, lang, attrs) : '';
    };
    return md;
}

// ------------------------------------------------------------ activation

function activate(context) {
    const nox = { language: 'nox', scheme: 'file' };
    providers.semanticTokens.onDidChangeSemanticTokens = colors.event;
    const lenses = new vscode.EventEmitter();
    providers.codeLens.onDidChangeCodeLenses = lenses.event;
    const files = vscode.workspace.createFileSystemWatcher('**/*.{nox,h}');
    const changed = type => uri => { for (const s of servers.values()) s.fileChanged(uri, type); };
    files.onDidCreate(changed(1));
    files.onDidChange(changed(2));
    files.onDidDelete(changed(3));
    context.subscriptions.push(
        output, diagnostics, colors, lenses, files,
        vscode.languages.registerDocumentSemanticTokensProvider(nox, providers.semanticTokens, legend),
        vscode.languages.registerDefinitionProvider(nox, providers.definition),
        vscode.languages.registerReferenceProvider(nox, providers.references),
        vscode.languages.registerDocumentHighlightProvider(nox, providers.highlights),
        vscode.languages.registerHoverProvider(nox, providers.hover),
        vscode.languages.registerDocumentSymbolProvider(nox, providers.symbols),
        vscode.languages.registerCompletionItemProvider(nox, providers.completion, '.'),
        vscode.languages.registerRenameProvider(nox, providers.rename),
        vscode.languages.registerDocumentFormattingEditProvider(nox, providers.formatting),
        vscode.languages.registerSignatureHelpProvider(nox, providers.signatureHelp,
            { triggerCharacters: ['(', ','], retriggerCharacters: [','] }),
        vscode.languages.registerCodeActionsProvider(nox, providers.codeActions,
            { providedCodeActionKinds: [vscode.CodeActionKind.QuickFix] }),
        vscode.languages.registerWorkspaceSymbolProvider(providers.workspaceSymbols),
        vscode.languages.registerCallHierarchyProvider(nox, providers.callHierarchy),
        vscode.languages.registerCodeLensProvider(nox, providers.codeLens),
        vscode.commands.registerCommand('nox.run', runCommand),
        vscode.commands.registerCommand('nox.test', testCommand),
        vscode.commands.registerCommand('nox.debug', debugCommand),
        vscode.commands.registerCommand('nox.restartServer', () => {
            for (const s of servers.values()) s.stop();
            servers.clear();
            diagnostics.clear();
            vscode.workspace.textDocuments.filter(isNox).forEach(d => serverFor(d.uri));
        }),
        vscode.workspace.onDidOpenTextDocument(doc => {
            if (!isNox(doc)) return;
            const s = serverFor(doc.uri);
            if (s) s.ready.then(() => s.didOpen(doc));
        }),
        vscode.workspace.onDidChangeTextDocument(e => {
            if (!isNox(e.document) || !e.contentChanges.length) return;
            const s = serverFor(e.document.uri);
            const version = e.document.version;
            if (s) s.ready.then(() => s.didChange(e.document, version, e.contentChanges));
        }),
        vscode.workspace.onDidSaveTextDocument(doc => {
            if (!isNox(doc)) return;
            const s = serverFor(doc.uri);
            if (s) s.ready.then(() => s.didSave(doc));
        }),
        vscode.workspace.onDidCloseTextDocument(doc => {
            diagnostics.delete(doc.uri);
            const s = isNox(doc) && servers.get(noxRoot(doc.uri));
            if (s) s.didClose(doc);
        }),
        vscode.workspace.onDidChangeConfiguration(e => {
            if (e.affectsConfiguration('nox.diagnostics') && !config().get('diagnostics')) diagnostics.clear();
            if (e.affectsConfiguration('nox.codeLens')) lenses.fire();
            if (e.affectsConfiguration('nox.path') || e.affectsConfiguration('nox.root')) {
                vscode.commands.executeCommand('nox.restartServer');
            }
        }),
        { dispose: () => { for (const s of servers.values()) s.stop(); } });
    vscode.workspace.textDocuments.filter(isNox).forEach(doc => serverFor(doc.uri));
    return { extendMarkdownIt };
}

module.exports = { activate, deactivate() { for (const s of servers.values()) s.stop(); } };
