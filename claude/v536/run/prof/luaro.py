"""The read-only tables of the engine, by content: python -B luaro.py FILE.heap [TOP]"""
import sys
from luaroots import *
h = Heap(sys.argv[1]); o = h.objects
idom, size, order = dominators(h)
registry = max((p for p in h.live if o[p][0] == TAB), key=lambda p: len(h.edges[p]))
rows = defaultdict(lambda: [0, 0])
for p in order:
    if p and idom.get(p) == registry and p in o and o[p][0] == UDATA:
        meta = next((t for t in h.edges[p] if t in o and o[t][0] == TAB), None)
        inner = string_field(h, meta, '__index') if meta else 0
        k = label(h, inner) if inner in o else 'userdata ' + (fields(h, meta) if meta else '')
        rows[k][0] += 1; rows[k][1] += size[p]
for k, (n, s) in sorted(rows.items(), key=lambda r: -r[1][1])[:int(sys.argv[2]) if len(sys.argv) > 2 else 30]:
    print('%5d %8.1f KiB  %s' % (n, s / 1024, k[:220]))
