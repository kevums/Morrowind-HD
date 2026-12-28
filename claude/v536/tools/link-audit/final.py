import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import json, re
import analyze
from analyze import load, DIAG, finals
idx = json.load(open('index.json', 'r', encoding='utf-8'))
def ab(x):
    if isinstance(x, str) and re.fullmatch(r'[0-9a-f]{64}', x): return x[:12]
    if isinstance(x, dict): return {k: ab(v) for k, v in x.items() if k not in ('added_sdk_headers', 'headers', 'added_headers', 'dependencies', 'sources', 'flags')}
    if isinstance(x, list): return [ab(v) for v in x][:6]
    return x
def names(h):
    out = []
    for k, table in (('json', idx['json']), ('obj', idx['obj'])):
        for full, refs in table.items():
            if full.startswith(h): out += refs
    return out
# 1. 5.27 vs 5.26 finals
a, b = finals(load('psreal-balmora-delivery-v513-r527b')), finals(load('psreal-balmora-delivery-v513-r526a'))
diff = [k for k in sorted(set(a) | set(b), key=str) if (a.get(k) or {}).get('after') != (b.get(k) or {}).get('after')]
print('5.27 vs 5.26 differing slots:', [(k, (a.get(k) or {}).get('after', '')[:12], (b.get(k) or {}).get('after', '')[:12]) for k in diff])
d27, d26 = load('psreal-balmora-delivery-v513-r527b'), load('psreal-balmora-delivery-v513-r526a')
print('alloc 527/526:', d27['allocator_object']['sha256'][:12], d26['allocator_object']['sha256'][:12])
# 2. unresolved receipts
d35 = load('psreal-balmora-delivery-v513-split520-tide535a')
for key in ('game_unit_receipts', 'scene_followup_receipts'):
    un = [(i, h[:12], h in d27[key]) for i, h in enumerate(d35[key]) if h not in idx['json']]
    print(key, 'unresolved in 535 (index, sha, also in 527):', un)
# 3. receipts
for unit in ('claude-timer-sample-sink-v526-a', 'claude-untextured-scene-v527-i', 'splitscreen-stall-scene-528-a', 'splitscreen-ancestors-scene-527i-a',
             'splitscreen-backend-526-bridge535a', 'splitscreen-device-526-shift1', 'splitscreen-device-524-a', 'splitscreen-sink-526-pack-a',
             'splitscreen-ui-bridge-535-a', 'splitscreen-range-526-a', 'splitscreen-settings-523', 'splitscreen-animation-strand534-a'):
    d = os.path.join(DIAG, unit)
    print('==', unit, sorted(os.listdir(d))[:14])
    for f in sorted(os.listdir(d)):
        if f.lower().endswith('.json') and os.path.getsize(os.path.join(d, f)) < 400000:
            try:
                j = json.load(open(os.path.join(d, f), 'r', encoding='utf-8'))
            except Exception as e:
                print('  ', f, 'ERR', e); continue
            s = json.dumps(ab(j))
            print('  ', f, s[:1100])
for h in ('8c7700a7caf9', '2e64dc1324ba', 'cd512471', '412867b7', '629c1f27', '35cab8b3', '7fd566c3', '80370efc', '53e6c39d', 'eade706a', 'fcce6637', '6836e20b', '0e2456bb', 'd1ba9206'):
    print(h, '->', names(h)[:4])
