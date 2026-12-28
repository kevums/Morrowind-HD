import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import json, re, fnmatch, datetime
from analyze import load, idx, DIAG, finals
A = 'psreal-balmora-delivery-v513-split520-tide535a'
B = 'psreal-balmora-delivery-v513-r527b'
def hexes(o, acc):
    if isinstance(o, str):
        if re.fullmatch(r'[0-9a-f]{64}', o): acc.add(o)
    elif isinstance(o, dict):
        for v in o.values(): hexes(v, acc)
    elif isinstance(o, list):
        for v in o: hexes(v, acc)
    return acc
da, db = load(A), load(B)
ha, hb = hexes(da, set()), hexes(db, set())
fa = {v['after'] for v in finals(da).values()}
fb = {v['after'] for v in finals(db).values()}
cut = datetime.datetime(2026, 12, 20).timestamp()
rows = []
for name, info in sorted(idx['folders'].items()):
    if not name.startswith('claude-'): continue
    files = info['files']
    newest = max([f['mtime'] for f in files] + [0])
    pat = fnmatch.fnmatch(name, 'claude-*v52*') or re.fullmatch(r'claude-.*v51[4-9].*', name) is not None
    if not (pat or newest >= cut): continue
    j = [f['sha256'] for f in files if f['name'].lower().endswith('.json') and 'sha256' in f]
    o = [f['sha256'] for f in files if f['name'].lower().endswith(('.obj', '.o')) and 'sha256' in f]
    in527 = any(x in hb for x in j + o); in535 = any(x in ha for x in j + o)
    fin527 = any(x in fb for x in o); fin535 = any(x in fa for x in o)
    desc = ''; member = ''
    nb = os.path.join(DIAG, name, 'native-build.json')
    if os.path.exists(nb):
        try:
            d = json.load(open(nb, 'r', encoding='utf-8'))
            desc = (d.get('description') or '')[:230]
            if 'members' in d: member = ','.join(f"{m.get('member_index')}:{m.get('member')}" for m in d['members'])[:120]
            else: member = f"{d.get('member_index', '')}:{d.get('member', '')}"
        except Exception as e:
            desc = 'ERR ' + str(e)
    rows.append((newest, name, in527, fin527, in535, fin535, member, desc, [f['name'] for f in files][:8]))
rows.sort()
for newest, name, in527, fin527, in535, fin535, member, desc, files in rows:
    t = datetime.datetime.fromtimestamp(newest).strftime('%m-%d %H:%M')
    s527 = 'FINAL' if fin527 else ('chain' if in527 else '-')
    s535 = 'FINAL' if fin535 else ('chain' if in535 else '-')
    print(f"{t} {name:<48} 527={s527:<5} 535={s535:<5} {member}")
    if s527 == '-' and s535 == '-':
        print(f"        files={files}")
        if desc: print(f"        desc={desc}")
