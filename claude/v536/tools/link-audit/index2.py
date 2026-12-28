# Pass 2: hash top-level *.json (<2 MiB) of every diagnostics folder not yet indexed (no objects), then
# hash objects only in folders whose JSON digest is referenced by one of the two link receipts.
import os, sys, json, hashlib, re, time
DIAG = r"H:\OpenMW PS3\openmw-ps3\artifacts\diagnostics"
def sha(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()
idx = json.load(open('index.json', 'r', encoding='utf-8'))
idx.setdefault('json_only', {})
t0 = time.time(); n = 0
for name in sorted(os.listdir(DIAG)):
    if name in idx['folders'] or name in idx['json_only']:
        continue
    d = os.path.join(DIAG, name)
    if not os.path.isdir(d):
        continue
    recs = []
    try:
        for e in os.scandir(d):
            if e.is_file() and e.name.lower().endswith('.json') and e.stat().st_size < 2 * 1024 * 1024:
                h = sha(e.path)
                idx['json'].setdefault(h, []).append(name + '/' + e.name)
                recs.append(e.name)
    except OSError as ex:
        print('ERR', name, ex)
    idx['json_only'][name] = recs
    n += 1
print('json-only folders', n, round(time.time() - t0, 1), 's; json digests', len(idx['json']))
def hexes(o, acc):
    if isinstance(o, str):
        if re.fullmatch(r'[0-9a-f]{64}', o): acc.add(o)
    elif isinstance(o, dict):
        for v in o.values(): hexes(v, acc)
    elif isinstance(o, list):
        for v in o: hexes(v, acc)
    return acc
want = set()
for link in ('psreal-balmora-delivery-v513-split520-tide535a', 'psreal-balmora-delivery-v513-r527b'):
    hexes(json.load(open(os.path.join(DIAG, link, 'result.json'), 'r', encoding='utf-8')), want)
folders = set()
for h in want:
    for ref in idx['json'].get(h, []):
        folders.add(ref.split('/')[0])
m = 0
idx.setdefault('obj_folders', [])
for name in sorted(folders):
    if name in idx['folders'] or name in idx['obj_folders']:
        continue
    d = os.path.join(DIAG, name)
    for e in os.scandir(d):
        if e.is_file() and e.name.lower().endswith(('.obj', '.o')) and e.stat().st_size < 64 * 1024 * 1024:
            idx['obj'].setdefault(sha(e.path), []).append(name + '/' + e.name)
    idx['obj_folders'].append(name); m += 1
json.dump(idx, open('index.json', 'w', encoding='utf-8'))
print('receipt-matched folders', len(folders), 'newly object-hashed', m, 'obj digests', len(idx['obj']), round(time.time() - t0, 1), 's')
