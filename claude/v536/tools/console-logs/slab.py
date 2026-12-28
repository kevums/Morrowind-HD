"""Slab census dumps. usage: slab.py <key> [name]  -> list dumps; slab.py <key> [name] --diff i j [--top N]"""
import sys
from common import *

args = sys.argv[1:]
key = args[0]
name = 'openmw-ps3-session.log'
diff = None
top = 18
i = 1
while i < len(args):
    if args[i] == '--diff':
        diff = (int(args[i + 1]), int(args[i + 2])); i += 3
    elif args[i] == '--top':
        top = int(args[i + 1]); i += 2
    else:
        name = args[i]; i += 1
s = session(key, name)
dumps = []
cur = None
for r in s:
    if r.get('event') != 'slab_classes':
        continue
    if r['c'] == 0:
        cur = dict(us=r['us'], seq=r['seq'], phase=r.get('phase'), kernel=r['kernel'], arena=r['arena'], used=r['used'],
                   classes={}, live=0, backed=0, lines=0)
        dumps.append(cur)
    if cur is None:
        continue
    cur['live'] += r['a']; cur['backed'] += r['b']; cur['lines'] += 1
    for part in r['detail'].split(','):
        if not part:
            continue
        size, rest = part.split(':')
        cnt, runs = rest.split('/')
        cur['classes'][int(size)] = (int(cnt), int(runs))
if diff is None:
    print('idx seq   utc          phase                    K     arena  used  | live   backed slack | lines objects')
    for n, d in enumerate(dumps):
        objs = sum(c for c, _ in d['classes'].values())
        print(f"{n:3d} {d['seq']:5d} {utc(d['us'])} {d['phase']:<24.24} {mib(d['kernel']):6.2f} {mib(d['arena']):6.2f} {mib(d['used']):6.2f} | "
              f"{mib(d['live']):6.2f} {mib(d['backed']):6.2f} {mib(d['backed']-d['live']):5.2f} | {d['lines']} {objs}")
else:
    a, b = dumps[diff[0]], dumps[diff[1]]
    print(f"A: idx {diff[0]} seq {a['seq']} {utc(a['us'])} K={mib(a['kernel'])} live={mib(a['live'])} backed={mib(a['backed'])}")
    print(f"B: idx {diff[1]} seq {b['seq']} {utc(b['us'])} K={mib(b['kernel'])} live={mib(b['live'])} backed={mib(b['backed'])}")
    rows = []
    for size in sorted(set(a['classes']) | set(b['classes'])):
        ca, ra = a['classes'].get(size, (0, 0))
        cb, rb = b['classes'].get(size, (0, 0))
        rows.append((size, ca, cb, (cb - ca) * size, ra, rb))
    tot = sum(r[3] for r in rows)
    print(f"total live-byte delta by class sizes: {tot/MIB:+.2f} MiB (nominal size x count)")
    print('size    countA  countB  dCount   dMiB   runsA runsB dRuns')
    for size, ca, cb, db, ra, rb in sorted(rows, key=lambda r: -abs(r[3]))[:top]:
        print(f"{size:6d} {ca:7d} {cb:7d} {cb-ca:+7d} {db/MIB:+7.2f}  {ra:5d} {rb:5d} {rb-ra:+5d}")
