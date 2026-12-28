"""What the engine's references into the script heap (the Lua registry's numbered slots) point to.
python -B claude/v536/next/luarefs.py FILE.heap [TOP]        FILE.heap from run/prof/luaheap.py take"""
import sys
from collections import Counter
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'run/prof'))
from luaheap import *
sys.stdout.reconfigure(encoding='utf-8')
h = Heap(sys.argv[1]); o = h.objects; top = int(sys.argv[2]) if len(sys.argv) > 2 else 25
reg = max((p for p in h.live if o[p][0] == TAB), key=lambda p: len(o[p][2][0]))
array = o[reg][2][0]
to = Counter(); kinds = Counter()
for i in range(0, len(array) - 15, 16):
    t = array[i + 8]
    if t & 15:
        kinds[NAMES.get(t & 63, t & 63)] += 1
        if t & COLLECTABLE:
            to[struct.unpack_from('>Q', array, i)[0]] += 1
def keys(p):
    a, node, meta = o[p][2]; out = []
    for i in range(0, len(node) - 23, 24):
        if node[i + 8] & 15:
            k = struct.unpack_from('>Q', node, i + 16)[0]; t = node[i + 9]
            out.append(h.text(k)[:26] if t & 15 == 4 else '<%s>' % NAMES.get(t & 63, t & 63))
    return sum(1 for i in range(0, len(a) - 15, 16) if a[i + 8] & 15), out
print('slots', len(array) // 16, 'used', sum(kinds.values()), dict(kinds))
print('different objects', len(to), '; references to objects that have more than one:', sum(n for n in to.values() if n > 1))
print('\nreferences  object')
for p, n in to.most_common(top):
    r = o.get(p)
    if r is None: print('%8d  %x (not copied)' % (n, p)); continue
    if r[0] == TAB:
        c, k = keys(p); print('%8d  table %d+%d {%s}' % (n, c, len(k), ', '.join(sorted(k)[:9])))
    else: print('%8d  %s' % (n, NAMES.get(r[0], r[0])))
shapes = Counter(); refs = Counter()
for p, n in to.items():
    r = o.get(p)
    if r is None: name = 'not copied'
    elif r[0] == TAB:
        c, k = keys(p); name = 'table %s{%s}' % ('[list]' if c else '', ', '.join(sorted(k)[:8]))
    else: name = NAMES.get(r[0], str(r[0]))
    shapes[name] += 1; refs[name] += n
print('\nreferences  objects  shape')
for name, n in refs.most_common(top): print('%8d %8d  %s' % (n, shapes[name], name[:200]))
