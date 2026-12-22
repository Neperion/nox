# gdb pretty printers for programs built by the Nox compiler: slices,
# strings, optionals, unions, arrays and tuples shown as Nox writes them.
# Debug builds load this file by themselves (their .debug_gdb_scripts
# section names it) once gdb is allowed to; or: `source <this file>`.
import gdb
import re

NOX_ITEMS = 64          # items of a slice or array shown at most (`set print elements` is used when set)


def nox_limit():
    try:
        n = gdb.parameter('print elements')
        return NOX_ITEMS if n is None else int(n)
    except gdb.error:
        return NOX_ITEMS


def nox_text(ptr, n):
    """`n` bytes at `ptr` as a Nox string literal."""
    shown = min(n, max(nox_limit(), 1) * 4)
    data = bytes(gdb.selected_inferior().read_memory(ptr, shown)) if shown else b''
    out = []
    for b in data:
        c = chr(b)
        if c in '"\\':
            out.append('\\' + c)
        elif c == '\n':
            out.append('\\n')
        elif c == '\t':
            out.append('\\t')
        elif 32 <= b < 127:
            out.append(c)
        else:
            out.append('\\x%02x' % b)
    more = '...' if shown < n else ''
    return '"' + ''.join(out) + '"' + more


def nox_item(v):
    """An item as Nox shows it: a `u8` or `i8` as a number, not a C char."""
    t = v.type.strip_typedefs()
    if t.code == gdb.TYPE_CODE_INT and t.sizeof == 1:
        return int(v)
    return v


class StrPrinter:
    """`*str` (`nox_str`): its text."""
    def __init__(self, val):
        self.val = val

    def to_string(self):
        n = int(self.val['len'])
        if n == 0:
            return '""'
        ptr = int(self.val['ptr'])
        if ptr == 0:
            return '""'
        try:
            return nox_text(ptr, n)
        except gdb.MemoryError:
            return '<unreadable text of %d bytes at 0x%x>' % (n, ptr)


class SlicePrinter:
    """`*[]T`: its items."""
    def __init__(self, val):
        self.val = val

    def to_string(self):
        return None

    def children(self):
        n = int(self.val['len'])
        ptr = self.val['ptr']
        for k in range(min(n, nox_limit())):
            yield '[%d]' % k, nox_item(ptr[k])

    def display_hint(self):
        return 'array'


class ArrayPrinter:
    """`[N]T`: its items (C wraps the array in a struct: `.a`)."""
    def __init__(self, val):
        self.val = val

    def to_string(self):
        return None

    def children(self):
        a = self.val['a']
        lo, hi = a.type.range()
        for k in range(lo, min(hi + 1, lo + nox_limit())):
            yield '[%d]' % k, nox_item(a[k])

    def display_hint(self):
        return 'array'


class OptPrinter:
    """`?T` kept as a value and a flag: `null` or the value."""
    def __init__(self, val):
        self.val = val

    def to_string(self):
        if not bool(self.val['has']):
            return 'null'
        return self.val['v'].format_string()


class UnionPrinter:
    """A tagged union: `.variant = payload` (its tag a C enum of
    `<type>_<variant>` names)."""
    def __init__(self, val, prefix):
        self.val = val
        self.prefix = prefix

    def variant(self):
        tag = self.val['tag']
        if tag.type.strip_typedefs().code != gdb.TYPE_CODE_ENUM:
            return None, None
        name = str(tag)
        if not name.startswith(self.prefix):
            return None, None            # (a tag no variant has: memory that isn't this union)
        member = name[len(self.prefix):]
        shown = member
        if member.endswith('_') and member[:-1] in NOX_RENAMED:
            shown = member[:-1]          # a variant C wouldn't take as a name (`int`, `len`)
        return shown, member

    def to_string(self):
        shown, member = self.variant()
        if shown is None:
            return '<tag %d>' % int(self.val['tag'].cast(gdb.lookup_type('long')))
        payload = self.payload(member)
        if payload is None:
            return '.' + shown
        return '.' + shown + ' = ' + payload.format_string()

    def payload(self, member):
        try:
            u = self.val['u']
        except gdb.error:
            return None
        names = [f.name for f in u.type.strip_typedefs().fields()]
        if member in names:
            return u[member]
        m = re.match(r'^(.*)_\d+$', member)     # (a name C spells like another's: its tag added)
        if m and m.group(1) in names:
            return u[m.group(1)]
        return None


class TuplePrinter:
    """`(a, b)`: its items `_0`, `_1`, ..."""
    def __init__(self, val):
        self.val = val

    def to_string(self):
        items = [self.val[f.name].format_string() for f in self.val.type.strip_typedefs().fields()
                 if not f.name.startswith('nox_pad')]       # (an optimized build's: Gen.pad)
        return '(' + ', '.join(items) + ')'


UNION_NAME = re.compile(r'^U_.*_\d+$')

# Names the compiler gives a `_` in C (grammar/backend.json: c_keywords and
# reserved_fields), shown without it.
NOX_RENAMED = set('''
    auto break case char const continue default do double else enum extern float for goto if
    inline int long register restrict return short signed sizeof static struct switch typedef
    union unsigned void volatile while main _Bool bool true false NULL asm typeof typeof_unqual
    alignas alignof constexpr nullptr static_assert thread_local unix linux i386 sun sparc mips
    vax stdin stdout stderr errno environ assert offsetof alloca u tag a v has ptr len
'''.split())


def nox_lookup(val):
    t = val.type.strip_typedefs()
    if t.code != gdb.TYPE_CODE_STRUCT:
        return None
    name = t.tag or val.type.name or ''
    if name == 'nox_str':
        return StrPrinter(val)
    if name.startswith('Slice_'):
        return SlicePrinter(val)
    if re.match(r'^Array\d+_\d+$', name):
        return ArrayPrinter(val)
    if name.startswith('Opt_'):
        fields = [f.name for f in t.fields()]
        if 'has' in fields and 'v' in fields:
            return OptPrinter(val)
        return None
    if name.startswith('Tuple_'):
        return TuplePrinter(val)
    if UNION_NAME.match(name):
        fields = [f.name for f in t.fields()]
        if 'tag' in fields:
            return UnionPrinter(val, name + '_')
    return None


try:
    from gdb.FrameDecorator import FrameDecorator
except ImportError:              # (a gdb without frame filters)
    FrameDecorator = None

if FrameDecorator is not None:
    class NoxFrame(FrameDecorator):
        """A frame of a Nox procedure: its Nox name (`f_look` is `look`)."""
        def function(self):
            name = super().function()
            if isinstance(name, str) and name.startswith('f_'):
                path = self.filename() or ''
                if path.endswith('.nox'):
                    return name[2:]
            return name

    class NoxFrameFilter:
        def __init__(self):
            self.name = 'nox'
            self.priority = 100
            self.enabled = True

        def filter(self, frames):
            return map(NoxFrame, frames)


def register(objfile=None):
    target = objfile if objfile is not None else gdb
    target.pretty_printers.append(nox_lookup)
    if FrameDecorator is not None:
        target.frame_filters['nox'] = NoxFrameFilter()


register(gdb.current_objfile())
