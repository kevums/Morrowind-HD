"""Script memory by the script that alone keeps it alive: python -B luawho.py FILE.heap [TOP] [SCRIPT for detail]
Every object gets the set of sandboxes it can be reached from; an object reached from one sandbox belongs to it."""
import sys
from collections import Counter, defaultdict
from luaheap import *
sys.stdout.reconfigure(encoding='utf-8')
h = Heap(sys.argv[1])
o = h.objects
top = int(sys.argv[2]) if len(sys.argv) > 2 else 30
detail = sys.argv[3] if len(sys.argv) > 3 else None
envs = [p for p in h.live if o[p][0] == TAB and string_field(h, p, '_G') == p]
files = {e: Counter() for e in envs}
direct = {}
for p in h.live:
    if o[p][0] == LCL:
        proto = o[p][2][0]
        for up in o[p][2][1:]:
            env = next(values(o[up][2]), 0) if up in o else 0
            if env in files and proto in o:
                files[env][h.text(o[proto][2][2]).strip('@')] += 1
                direct[p] = env
spread = Counter(n for f in files.values() for n in f)
name = {e: (min(f, key=lambda n: (spread[n], -f[n])) if f else '(no functions)') for e, f in files.items()}
bit = {e: 1 << i for i, e in enumerate(envs)}
# The registry table itself reaches everything, so start from what it holds.
registry = h.roots[0] if hasattr(h, 'roots') else 0
starts = set()
for r in h.roots:
    starts.update(h.edges[r])
    starts.add(r)
big = max((p for p in h.live if o[p][0] == TAB), key=lambda p: len(h.edges[p]))   # the registry
mark = dict.fromkeys(h.live, 0)
work = []
def give(p, m):
    if p != big and p in mark and mark[p] | m != mark[p]:
        mark[p] |= m
        work.append(p)
for e in envs:
    give(e, bit[e])
for p, e in direct.items():
    give(p, bit[e])
# Tables the engine holds (handler lists, interfaces) belong to the sandbox of the functions in them.
for p in h.edges[big]:
    if p in o and o[p][0] in (TAB, LCL) and not mark[p]:
        owners_ = {direct[q] for q in h.edges[p] if q in direct}
        if len(owners_) == 1:
            give(p, bit[owners_.pop()])
while work:
    p = work.pop()
    for t in h.edges[p]:
        give(t, mark[p])
alone, kinds = defaultdict(int), defaultdict(Counter)
shared = Counter(); none = Counter()
back = {v: k for k, v in bit.items()}
for p, m in mark.items():
    k = NAMES[o[p][0]]
    if m == 0:
        none[k] += o[p][1]
    elif m & (m - 1):
        shared[k] += o[p][1]
    else:
        alone[back[m]] += o[p][1]
        kinds[back[m]][k] += o[p][1]
rows = defaultdict(lambda: [0, 0, Counter(), 0])
for e in envs:
    r = rows[name[e]]
    r[0] += 1
    r[1] += alone[e]
    r[2] += kinds[e]
    r[3] = max(r[3], len(files[e]))
order = ['tables', 'function code', 'Lua closures', 'upvalues', 'short strings', 'long strings', 'userdata', 'C closures']
print('%5s %8s %6s ' % ('count', 'KiB', 'files') + ' '.join('%7s' % n.split()[0][:7] for n in order) + '  script')
for n, (c, s, k, f) in sorted(rows.items(), key=lambda r: -r[1][1])[:top]:
    print('%5d %8.1f %6d ' % (c, s / 1024, f) + ' '.join('%7.1f' % (k[x] / 1024) for x in order) + '  ' + n[-70:])
print('%5d %8.1f        ' % (len(envs), sum(alone.values()) / 1024) + ' '.join('%7.1f' % (sum(k[x] for k in kinds.values()) / 1024) for x in order) + '  all sandboxes')
print('      %8.1f        ' % (sum(shared.values()) / 1024) + ' '.join('%7.1f' % (shared[x] / 1024) for x in order) + '  reached from several')
print('      %8.1f        ' % (sum(none.values()) / 1024) + ' '.join('%7.1f' % (none[x] / 1024) for x in order) + '  engine only')
