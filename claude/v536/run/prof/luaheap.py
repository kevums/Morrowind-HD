"""Census of the game's Lua heap, read from outside a running emulator (Lua 5.4.8, 64-bit, big endian).

python -B luaheap.py take LINK_FOLDER OUT.heap       stop the emulator for about a second, copy the heap's objects
python -B luaheap.py show OUT.heap [--top N] [--dup] [--owners] [--tables]

take needs the emulator to be running. It is for memory runs only: it stops the game while it copies, so never use it
in a run whose frame times count.
"""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from pathlib import Path
import ctypes
import ctypes.wintypes as W
import pickle
import re
import struct
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
BASE = 0x300000000
STR, LSTR, TAB, LCL, LCF, CCL, UDATA, THREAD, UPVAL, PROTO = 4, 20, 5, 6, 22, 38, 7, 8, 9, 10
NAMES = {STR: 'short strings', LSTR: 'long strings', TAB: 'tables', LCL: 'Lua closures', CCL: 'C closures',
         UDATA: 'userdata', THREAD: 'threads', UPVAL: 'upvalues', PROTO: 'function code'}
COLLECTABLE = 64


class Memory:
    """Guest memory by 64 KiB page, each read once."""

    def __init__(self):
        k = self.k = ctypes.WinDLL('kernel32', use_last_error=True)
        k.OpenProcess.restype = W.HANDLE
        k.ReadProcessMemory.argtypes = [W.HANDLE, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
        out = subprocess.run(['tasklist', '/FI', 'IMAGENAME eq rpcs3.exe', '/FO', 'CSV', '/NH'], capture_output=True, text=True).stdout
        found = re.search(r'"rpcs3.exe","(\d+)"', out)
        assert found, 'the emulator is not running'
        self.handle = k.OpenProcess(0x0410 | 0x0800, False, int(found[1]))   # read, query, suspend
        assert self.handle, ctypes.get_last_error()
        self.pages = {}

    def raw(self, address, size):
        b = ctypes.create_string_buffer(size)
        got = ctypes.c_size_t()
        ok = self.k.ReadProcessMemory(self.handle, ctypes.c_void_p(address), b, size, ctypes.byref(got))
        return b.raw[:got.value] if ok else b''

    def __call__(self, address, size):
        """Guest bytes; empty when unmapped."""
        if not 0x10000 <= address < 0xE0000000 or size <= 0:
            return b''
        first, last = address >> 16, (address + size - 1) >> 16
        parts = []
        for page in range(first, last + 1):
            if page not in self.pages:
                self.pages[page] = self.raw(BASE + (page << 16), 0x10000)
            parts.append(self.pages[page])
        if first == last:
            return parts[0][address & 0xFFFF:(address & 0xFFFF) + size]
        if any(len(p) != 0x10000 for p in parts):
            return b''
        return b''.join(parts)[address & 0xFFFF:(address & 0xFFFF) + size]

    def stop(self, on):
        nt = ctypes.WinDLL('ntdll')
        (nt.NtSuspendProcess if on else nt.NtResumeProcess)(W.HANDLE(self.handle))


def take(link, target):
    import luastack
    memory = Memory()
    reader = luastack.Reader(lambda a, n: memory.raw(a, n), BASE, link)
    assert reader.L, 'no Lua state found'
    began = time.time()
    memory.stop(True)
    try:
        q = lambda a: struct.unpack('>Q', memory(a, 8).rjust(8, b'\0'))[0]
        G = q(reader.L + 24)
        head = memory(G, 0x400)
        total, debt, estimate = struct.unpack_from('>3q', head, 16)
        info = dict(L=reader.L, G=G, bytes=total + debt, debt=debt, estimate=estimate, state=head[101],
                    pause=head[108] * 4, stepmul=head[109] * 4, stepsize=head[110], strings=struct.unpack_from('>ii', head, 56))
        objects = {}
        for offset, which in ((112, 'all'), (128, 'finobj'), (176, 'tobefnz'), (184, 'fixed')):
            p = struct.unpack_from('>Q', head, offset)[0]
            while p and p not in objects:
                d = memory(p, 64)
                if len(d) < 16:
                    info['broken'] = hex(p)
                    break
                following, tt = struct.unpack_from('>QB', d, 0)
                tt &= 63
                extra = None
                if tt in (STR, LSTR):
                    size = d[11] if tt == STR else struct.unpack_from('>Q', d, 16)[0]
                    extra = memory(p + 24, min(size, 400))
                    row = (tt, 25 + size, extra, size)
                elif tt == TAB:
                    flags, logs, limit = d[10], d[11], struct.unpack_from('>I', d, 12)[0]
                    array, node, lastfree, meta = struct.unpack_from('>4Q', d, 16)
                    real = limit
                    if flags & 128 and limit & (limit - 1):
                        real = 1 << limit.bit_length()
                    slots = 1 << logs if lastfree else 0
                    row = (tt, 56 + 16 * real + 24 * slots, (memory(array, 16 * real) if real else b'', memory(node, 24 * slots) if slots else b'', meta), (real, slots))
                elif tt == PROTO:
                    d = memory(p, 128)
                    ups, k, code, line, subs, locs, absl, first, last = struct.unpack_from('>9i', d, 16)
                    pk, pcode, pp, pup, pline, pabs, ploc, source = struct.unpack_from('>8Q', d, 56)
                    size = 128 + 16 * k + 4 * code + line + 8 * subs + 16 * locs + 8 * absl + 16 * ups
                    row = (tt, size, (memory(pk, 16 * k) if k else b'', memory(pp, 8 * subs) if subs else b'', source,
                                      memory(ploc, 16 * locs) if locs else b'', memory(pup, 16 * ups) if ups else b''),
                           (first, last, code, k, line + 8 * absl, locs))
                elif tt == LCL:
                    n = d[10]
                    d = memory(p, 32 + 8 * n)
                    row = (tt, 32 + 8 * n, struct.unpack_from('>%dQ' % (n + 1), d, 24), n)
                elif tt == CCL:
                    n = d[10]
                    d = memory(p, 32 + 16 * n)
                    row = (tt, 32 + 16 * n, d[32:], struct.unpack_from('>Q', d, 24)[0])
                elif tt == UDATA:
                    n = struct.unpack_from('>H', d, 10)[0]
                    size, meta = struct.unpack_from('>2Q', d, 16)
                    row = (tt, (40 + 16 * n if n else 32) + size, (memory(p + 40, 16 * n) if n else b'', meta), size)
                elif tt == UPVAL:
                    v = struct.unpack_from('>Q', d, 16)[0]
                    row = (tt, 40, memory(v, 16), v == p + 24)
                elif tt == THREAD:
                    d = memory(p, 0xD0)
                    top, _, _, last, stack = struct.unpack_from('>5Q', d, 16)
                    row = (tt, 208 + last - stack + 80, memory(stack, min(top - stack, 1 << 20)), None)
                else:
                    info['broken'] = 'type %d at %x' % (tt, p)
                    break
                objects[p] = row
                p = following
        info['registry'] = head[64:80]
        info['metatables'] = [struct.unpack_from('>Q', head, 0)[0]]
        info['mainthread'] = memory(reader.L, 0xD0)
        top, _, _, last, stack = struct.unpack_from('>5Q', info['mainthread'], 16)
        info['mainstack'] = memory(stack, min(top - stack, 1 << 20))
    finally:
        memory.stop(False)
    info['seconds'] = time.time() - began
    Path(target).write_bytes(pickle.dumps((info, objects), protocol=4))
    print('%d objects, %.2f MiB in use by Lua, stopped the game for %.2f s' % (len(objects), info['bytes'] / 2**20, info['seconds']))
    print({k: v for k, v in info.items() if not isinstance(v, (bytes, list))})


def values(raw):
    """The collectable objects in an array of TValue."""
    for i in range(0, len(raw) - 15, 16):
        if raw[i + 8] & COLLECTABLE:
            yield struct.unpack_from('>Q', raw, i)[0]


class Heap:
    def __init__(self, path):
        self.info, self.objects = pickle.loads(Path(path).read_bytes())
        self.edges = {}
        for p, row in self.objects.items():
            self.edges[p] = [t for t in self.refs(row) if t in self.objects]
        root = [struct.unpack('>Q', self.info['registry'][:8])[0], *values(self.info['mainstack'])]
        self.roots = [r for r in root if r in self.objects]
        live, stack = set(self.roots), list(self.roots)
        while stack:
            for t in self.edges[stack.pop()]:
                if t not in live:
                    live.add(t)
                    stack.append(t)
        self.live = live

    @staticmethod
    def refs(row):
        tt, _, data, _ = row
        if tt == TAB:
            array, node, meta = data
            out = list(values(array))
            for i in range(0, len(node) - 23, 24):
                if node[i + 8] & 15:   # a value is there
                    if node[i + 8] & COLLECTABLE:
                        out.append(struct.unpack_from('>Q', node, i)[0])
                    if node[i + 9] & COLLECTABLE:
                        out.append(struct.unpack_from('>Q', node, i + 16)[0])
            if meta:
                out.append(meta)
            return out
        if tt == PROTO:
            k, subs, source, locs, ups = data
            out = list(values(k)) + [x for x, in struct.iter_unpack('>Q', subs)] + [source]
            out += [struct.unpack_from('>Q', locs, i)[0] for i in range(0, len(locs), 16)]
            return out + [struct.unpack_from('>Q', ups, i)[0] for i in range(0, len(ups), 16)]
        if tt == LCL:
            return list(data)
        if tt == CCL:
            return list(values(data))
        if tt == UDATA:
            return list(values(data[0])) + ([data[1]] if data[1] else [])
        if tt in (UPVAL, THREAD):
            return list(values(data))
        return []

    def text(self, p):
        row = self.objects.get(p)
        return row[2].decode('utf-8', 'replace') if row and row[0] in (STR, LSTR) else ''


def kb(n):
    return '%9.1f' % (n / 1024)


def show(path, a):
    h = Heap(path)
    o = h.objects
    print('Lua uses %.2f MiB; objects %d of which reachable %d; garbage collector state %d, pause %d, step multiplier %d, step size 2^%d'
          % (h.info['bytes'] / 2**20, len(o), len(h.live), h.info['state'], h.info['pause'], h.info['stepmul'], h.info['stepsize']))
    rows, dead = defaultdict(lambda: [0, 0]), defaultdict(lambda: [0, 0])
    for p, (tt, size, _, _) in o.items():
        r = (rows if p in h.live else dead)[tt]
        r[0] += 1
        r[1] += size
    print('\n%-16s %8s %10s   %s' % ('kind', 'live', 'KiB', 'waiting to be collected'))
    for tt, (n, size) in sorted(rows.items(), key=lambda x: -x[1][1]):
        print('%-16s %8d %s   %d, %s KiB' % (NAMES.get(tt, tt), n, kb(size), dead[tt][0], kb(dead[tt][1]).strip()))
    print('%-16s %8d %s   %d, %s KiB' % ('all', len(h.live), kb(sum(r[1] for r in rows.values())), sum(r[0] for r in dead.values()),
                                        kb(sum(r[1] for r in dead.values())).strip()))
    # Script code: a main function is one no other prototype holds.
    held = set()
    for p in h.live:
        if o[p][0] == PROTO:
            held.update(x for x, in struct.iter_unpack('>Q', o[p][2][1]))
    code = defaultdict(list)
    for p in h.live:
        if o[p][0] == PROTO and p not in held:
            total, stack, parts, own = 0, [p], Counter(), 0
            while stack:
                x = stack.pop()
                row = o.get(x)
                if not row:
                    continue
                total += row[1]
                parts['code'] += 4 * row[3][2]
                parts['constants'] += 16 * row[3][3]
                parts['lines'] += row[3][4]
                parts['locals'] += 16 * row[3][5]
                parts['functions'] += 1
                stack += [y for y, in struct.iter_unpack('>Q', row[2][1])]
            code[h.text(o[p][2][2]).strip('@')].append((total, parts))
    # What sharing would leave: every function once. A main function usually dies after its file has run; its inner
    # functions live on by themselves, so functions are compared one by one.
    single = {}
    for p in h.live:
        if o[p][0] == PROTO:
            row = o[p]
            single[(row[3][0], row[3][1], row[3][2], h.text(row[2][2]))] = row[1]
    everything = sum(o[p][1] for p in h.live if o[p][0] == PROTO)
    print('\nfunctions: %d live, %d different; %s KiB, once each %s KiB' % (
        sum(o[p][0] == PROTO for p in h.live), len(single), kb(everything).strip(), kb(sum(single.values())).strip()))
    allcode = sum(t for v in code.values() for t, _ in v)
    once = sum(max(t for t, _ in v) for v in code.values())
    print('\nscript code: %d files, %d copies, %s KiB; one copy of each would be %s KiB' % (len(code), sum(map(len, code.values())), kb(allcode).strip(), kb(once).strip()))
    parts = Counter()
    for v in code.values():
        for _, p in v:
            parts.update(p)
    print('   ', ', '.join('%s %s KiB' % (k, kb(v).strip()) if k != 'functions' else '%d functions' % v for k, v in parts.most_common()))
    print('\n%6s %10s %10s  %s' % ('copies', 'KiB each', 'KiB', 'file'))
    for name, v in sorted(code.items(), key=lambda x: -sum(t for t, _ in x[1]))[:a.top]:
        print('%6d %s %s  %s' % (len(v), kb(v[0][0]), kb(sum(t for t, _ in v)), name[:110].replace('\n', ' ')))
    if a.owners or a.tables:
        owners(h, a)


def dominators(h):
    """Immediate dominators of the live objects below one common root (Cooper, Harvey and Kennedy)."""
    order, index, stack = [], {}, []
    root = 0
    edges = dict(h.edges)
    edges[root] = h.roots
    seen = {root}
    stack.append((root, iter(edges[root])))
    while stack:
        p, it = stack[-1]
        for t in it:
            if t not in seen:
                seen.add(t)
                stack.append((t, iter(edges[t])))
                break
        else:
            stack.pop()
            order.append(p)
    index = {p: i for i, p in enumerate(order)}
    before = defaultdict(list)
    for p in order:
        for t in edges[p]:
            before[t].append(p)
    idom = {root: root}
    changed = True
    while changed:
        changed = False
        for p in reversed(order):
            if p == root:
                continue
            new = None
            for q in before[p]:
                if q in idom:
                    if new is None:
                        new = q
                    else:
                        x = q
                        while x != new:
                            while index[x] < index[new]:
                                x = idom[x]
                            while index[new] < index[x]:
                                new = idom[new]
            if idom.get(p) != new:
                idom[p] = new
                changed = True
    size = {p: (h.objects[p][1] if p else 0) for p in order}
    for p in order:   # children before parents
        if p != root:
            size[idom[p]] += size[p]
    return idom, size, order


def string_field(h, p, key):
    """The pointer stored under a string key of a table, 0 if there is none."""
    node = h.objects[p][2][1]
    for i in range(0, len(node) - 23, 24):
        if node[i + 9] & 15 == 4 and node[i + 8] & 64 and h.text(struct.unpack_from('>Q', node, i + 16)[0]) == key:
            return struct.unpack_from('>Q', node, i)[0]
    return 0


def owners(h, a):
    """Memory only one script sandbox keeps alive: sandboxes are the tables whose _G is themselves."""
    o = h.objects
    idom, size, order = dominators(h)
    # A sandbox is a table whose _G is itself. Its files are those of the functions that have it as an upvalue; the
    # script itself is the file only this kind of sandbox runs, so the least common file names it.
    boxes = {p: Counter() for p in h.live if o[p][0] == TAB and string_field(h, p, '_G') == p}
    for p in h.live:
        if o[p][0] == LCL:
            proto = o[p][2][0]
            for up in o[p][2][1:]:
                env = next(values(o[up][2]), 0) if up in o else 0
                if env in boxes and proto in o:
                    boxes[env][h.text(o[proto][2][2]).strip('@')] += 1
    spread = Counter(name for files in boxes.values() for name in files)
    rows = defaultdict(lambda: [0, 0, 0])
    for env, files in boxes.items():
        name = min(files, key=lambda n: (spread[n], -files[n])) if files else '(no functions)'
        rows[name][0] += 1
        rows[name][1] += size[env]
        rows[name][2] = max(rows[name][2], len(files))
    if a.owners:
        print('\nmemory only one sandbox keeps alive\n%6s %10s %6s  %s' % ('count', 'KiB', 'files', 'script'))
        for name, (n, s, f) in sorted(rows.items(), key=lambda x: -x[1][1])[:a.top]:
            print('%6d %s %6d  %s' % (n, kb(s), f, name[:140]))
        print('%6d %s         all sandboxes' % (sum(r[0] for r in rows.values()), kb(sum(r[1] for r in rows.values()))))
    if a.tables:
        print('\nlargest holders (retained KiB, own KiB, kind, how it is reached)')
        parent = {}
        queue = list(h.roots)
        for r in queue:
            parent[r] = 0
        i = 0
        while i < len(queue):
            p = queue[i]
            i += 1
            for t in h.edges[p]:
                if t not in parent:
                    parent[t] = p
                    queue.append(t)
        big = sorted((p for p in h.live if o[p][0] in (TAB, UDATA, LCL)), key=lambda p: -size[p])[:a.top]
        for p in big:
            print('%s %s %-12s %s' % (kb(size[p]), kb(o[p][1]), NAMES[o[p][0]], where(h, parent, p)))


def key_of(h, holder, p):
    o = h.objects
    row = o[holder]
    if row[0] == TAB:
        array, node, meta = row[2]
        if meta == p:
            return '<meta>'
        for i in range(0, len(array) - 15, 16):
            if array[i + 8] & COLLECTABLE and struct.unpack_from('>Q', array, i)[0] == p:
                return '[%d]' % (i // 16 + 1)
        for i in range(0, len(node) - 23, 24):
            if node[i + 8] & COLLECTABLE and struct.unpack_from('>Q', node, i)[0] == p:
                k = struct.unpack_from('>Q', node, i + 16)[0]
                kt = node[i + 9]
                return '.' + h.text(k)[:40] if kt & 15 == 4 else '[%s]' % (NAMES.get(kt & 63, k if kt == 3 else kt))
            if node[i + 9] & COLLECTABLE and struct.unpack_from('>Q', node, i + 16)[0] == p:
                return '<key>'
    if row[0] == LCL:
        return '<closure %s:%d>' % (h.text(o[row[2][0]][2][2]).split('/')[-1], o[row[2][0]][3][0]) if row[2][0] in o else '<closure>'
    return '<%s>' % NAMES.get(row[0], row[0]).rstrip('s')


def where(h, parent, p):
    out = []
    while p in parent and parent[p] and len(out) < 14:
        out.append(key_of(h, parent[p], p))
        p = parent[p]
    return ' '.join(reversed(out))[-230:]


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    cli = ArgumentParser()
    cli.add_argument('what', choices=('take', 'show'))
    cli.add_argument('first')
    cli.add_argument('second', nargs='?')
    cli.add_argument('--top', type=int, default=40)
    cli.add_argument('--owners', action='store_true')
    cli.add_argument('--tables', action='store_true')
    a = cli.parse_args()
    take(Path(a.first), a.second) if a.what == 'take' else show(a.first, a)
