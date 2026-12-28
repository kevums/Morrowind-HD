import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import json, re
import analyze
from analyze import load, DIAG, finals, chains
idx = json.load(open('index.json', 'r', encoding='utf-8'))
analyze.idx = idx
A = 'psreal-balmora-delivery-v513-split520-tide535a'
B = 'psreal-balmora-delivery-v513-r527b'
da, db = load(A), load(B)
def hexes(o, acc):
    if isinstance(o, str):
        if re.fullmatch(r'[0-9a-f]{64}', o): acc.add(o)
    elif isinstance(o, dict):
        for v in o.values(): hexes(v, acc)
    elif isinstance(o, list):
        for v in o: hexes(v, acc)
    return acc
ha, hb = hexes(da, set()), hexes(db, set())
# folders whose receipt json is referenced by each link
def ref_folders(hs):
    s = {}
    for h in hs:
        for ref in idx['json'].get(h, []):
            s.setdefault(ref.split('/')[0], []).append(ref)
    return s
ra, rb = ref_folders(ha), ref_folders(hb)
def unit(h, refs):
    if not h: return None
    v = idx['obj'].get(h, [])
    names = [x.split('/')[0] for x in v]
    pref = [n for n in names if n in refs]
    if pref: return '+'.join(sorted(set(pref)))
    if names: return '(' + '|'.join(sorted(set(names))[:3]) + (',...' if len(set(names)) > 3 else '') + ')'
    return '?'
fa, fb = finals(da), finals(db)
keys = sorted(set(fa) | set(fb), key=lambda k: (k[0], k[1] if k[1] is not None else -1, k[2] or ''))
rows = []
for k in keys:
    a = fa.get(k); b = fb.get(k)
    ah = a['after'] if a else None; bh = b['after'] if b else None
    rows.append(dict(group=k[0], index=k[1], name=k[2], h535=ah, u535=unit(ah, ra), h527=bh, u527=unit(bh, rb), same=ah == bh,
                     steps535=len(a['steps']) if a else 0, steps527=len(b['steps']) if b else 0))
json.dump(rows, open('table.json', 'w'), indent=1)
for r in rows:
    print(f"{'SAME' if r['same'] else 'DIFF'} {r['group']}:{r['index']}:{r['name']} | 535 {str(r['h535'])[:12]} {r['u535']} | 527 {str(r['h527'])[:12]} {r['u527']}")
unres = [r for r in rows if r['u535'] == '?']
print('unresolved 535 finals:', len(unres))
# receipts unresolved
ua = [h for h in set(da['game_unit_receipts']) | set(da['scene_followup_receipts']) if h not in idx['json']]
print('unresolved game/scene receipts in 535:', len(ua))
