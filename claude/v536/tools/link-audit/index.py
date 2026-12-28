# Build digest index of receipt folders (top-level JSON files + object files) for name-pattern folders.
import os, sys, json, hashlib, fnmatch, time
DIAG = r"H:\OpenMW PS3\openmw-ps3\artifacts\diagnostics"
patterns = sys.argv[2:]
out = sys.argv[1]
def sha(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()
idx = {'json': {}, 'obj': {}, 'folders': {}}
if os.path.exists(out):
    idx = json.load(open(out, 'r', encoding='utf-8'))
names = sorted(os.listdir(DIAG))
t0 = time.time()
n = 0
for name in names:
    if not any(fnmatch.fnmatch(name, p) for p in patterns):
        continue
    if name in idx['folders']:
        continue
    d = os.path.join(DIAG, name)
    if not os.path.isdir(d):
        continue
    files = []
    try:
        ents = list(os.scandir(d))
    except OSError as e:
        print('ERR', name, e); continue
    for e in ents:
        if not e.is_file():
            continue
        low = e.name.lower()
        st = e.stat()
        rec = {'name': e.name, 'bytes': st.st_size, 'mtime': st.st_mtime}
        if low.endswith('.json') and st.st_size < 8 * 1024 * 1024:
            rec['sha256'] = sha(e.path)
            idx['json'].setdefault(rec['sha256'], []).append(name + '/' + e.name)
        elif (low.endswith('.obj') or low.endswith('.o')) and st.st_size < 64 * 1024 * 1024:
            rec['sha256'] = sha(e.path)
            idx['obj'].setdefault(rec['sha256'], []).append(name + '/' + e.name)
        files.append(rec)
    idx['folders'][name] = {'files': files, 'mtime': os.stat(d).st_mtime}
    n += 1
json.dump(idx, open(out, 'w', encoding='utf-8'))
print('indexed', n, 'folders in', round(time.time() - t0, 1), 's; json digests', len(idx['json']), 'obj digests', len(idx['obj']), 'folders', len(idx['folders']))
