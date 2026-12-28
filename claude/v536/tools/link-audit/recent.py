import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import json, re, datetime, hashlib
from analyze import load, DIAG
idx = json.load(open('index.json', 'r', encoding='utf-8'))
def hexes(o, acc):
    if isinstance(o, str):
        if re.fullmatch(r'[0-9a-f]{64}', o): acc.add(o)
    elif isinstance(o, dict):
        for v in o.values(): hexes(v, acc)
    elif isinstance(o, list):
        for v in o: hexes(v, acc)
    return acc
ha = hexes(load('psreal-balmora-delivery-v513-split520-tide535a'), set())
hb = hexes(load('psreal-balmora-delivery-v513-r527b'), set())
rev = {}
for h, refs in idx['json'].items():
    for r in refs: rev.setdefault(r.split('/')[0], []).append(h)
cut = datetime.datetime(2026, 12, 20).timestamp()
rows = []
for e in os.scandir(DIAG):
    if not e.is_dir(): continue
    n = e.name
    if n.startswith(('claude-', 'psreal-balmora-delivery-')) or 'package' in n: continue
    m = e.stat().st_mtime
    if m < cut: continue
    hs = rev.get(n, [])
    rows.append((m, n, any(h in hb for h in hs), any(h in ha for h in hs)))
rows.sort()
other = [r for r in rows if not r[1].startswith('splitscreen-')]
print('non-claude, non-splitscreen, non-link folders dated >= 12-20:', len(other))
for m, n, b, a in other:
    print(' ', datetime.datetime.fromtimestamp(m).strftime('%m-%d %H:%M'), n, '527' if b else '-', '535' if a else '-')
sp = [r for r in rows if r[1].startswith('splitscreen-')]
print('splitscreen-* folders dated >= 12-20:', len(sp), '; referenced by 5.35 link:', sum(1 for r in sp if r[3]))
print('splitscreen-* NOT referenced by 5.35, dated 12-21 >= 19:30:')
for m, n, b, a in sp:
    if not a and m >= datetime.datetime(2026, 12, 21, 19, 30).timestamp():
        print(' ', datetime.datetime.fromtimestamp(m).strftime('%m-%d %H:%M'), n)
print('splitscreen-* referenced by 5.35:')
for m, n, b, a in sp:
    if a: print(' ', datetime.datetime.fromtimestamp(m).strftime('%m-%d %H:%M'), n)
