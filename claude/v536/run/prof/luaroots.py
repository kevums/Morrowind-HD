"""What hangs directly below the registry: python -B luaroots.py FILE.heap [TOP] [OTHER.heap to subtract by name]"""
import sys
from collections import Counter, defaultdict
from luaheap import *
sys.stdout.reconfigure(encoding='utf-8')


def fields(h, p, n=7):
    o = h.objects
    array, node, meta = o[p][2]
    keys = []
    for i in range(0, len(node) - 23, 24):
        if node[i + 8] & 15:
            k = struct.unpack_from('>Q', node, i + 16)[0]
            t = node[i + 9]
            keys.append(h.text(k) if t & 15 == 4 else '<%s>' % NAMES.get(t & 63, t & 63))
    count = sum(1 for i in range(0, len(array) - 15, 16) if array[i + 8] & 15)
    text = ', '.join(sorted(k[:22] for k in keys)[:n])
    return '%d+%d {%s}' % (count, len(keys), text)


def label(h, p):
    o = h.objects
    r = o[p]
    if r[0] == TAB:
        return 'table ' + fields(h, p)
    if r[0] == UDATA:
        return 'userdata -> ' + ' | '.join(NAMES[o[t][0]] + ((' ' + fields(h, t, 5)) if o[t][0] == TAB else '') for t in h.edges[p][:2] if t in o)
    if r[0] == LCL:
        proto = r[2][0]
        return 'function %s:%d' % (h.text(o[proto][2][2]).strip('@'), o[proto][3][0]) if proto in o else 'function'
    return NAMES[r[0]]


def under(name):
    h = Heap(name)
    o = h.objects
    idom, size, order = dominators(h)
    registry = max((p for p in h.live if o[p][0] == TAB), key=lambda p: len(h.edges[p]))
    rows = defaultdict(lambda: [0, 0])
    for p in order:
        if p and idom.get(p) == registry and p in o:
            r = rows[label(h, p)]
            r[0] += 1
            r[1] += size[p]
    return h, rows, size


if __name__ == '__main__':
    top = int(sys.argv[2]) if len(sys.argv) > 2 else 40
    h, rows, size = under(sys.argv[1])
    print('%d things below the registry, %.1f KiB' % (sum(r[0] for r in rows.values()), sum(r[1] for r in rows.values()) / 1024))
    if len(sys.argv) > 3:
        other = under(sys.argv[3])[1]
        rows = {k: [n - other[k][0] if k in other else n, s - (other[k][1] if k in other else 0)] for k, (n, s) in rows.items()}
    for k, (n, s) in sorted(rows.items(), key=lambda r: -r[1][1])[:top]:
        print('%5d %8.1f KiB  %s' % (n, s / 1024, k[:200]))
