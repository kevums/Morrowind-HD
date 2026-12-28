import json, sys, os, collections
DIAG = r"H:\OpenMW PS3\openmw-ps3\artifacts\diagnostics"
name = sys.argv[1]
d = json.load(open(os.path.join(DIAG, name, 'result.json'), 'r', encoding='utf-8'))
files = d['unpacked']['files']
k0 = next(iter(files))
print('package', name, 'version', d.get('version'), 'files', len(files), 'bytes', d.get('bytes'), 'link', d.get('link'), 'baseline', d.get('baseline'))
print('sample entry:', k0, json.dumps(files[k0])[:200])
def size(v):
    if isinstance(v, dict):
        for k in ('bytes', 'size', 'length'):
            if k in v: return v[k]
        return None
    if isinstance(v, int): return v
    return None
cfg = sorted(k for k in files if k.startswith('USRDIR/config/'))
print('USRDIR/config entries:', len(cfg))
for k in cfg:
    print('   ', k, json.dumps(files[k])[:160])
for pref in ('USRDIR/userdata/openmw/watercraft/', 'USRDIR/userdata/openmw/inventory-redone/'):
    sel = [k for k in files if k.startswith(pref)]
    tot = sum(size(files[k]) or 0 for k in sel)
    print(pref, 'files', len(sel), 'bytes', tot, 'sizes_known', all(size(files[k]) is not None for k in sel))
    ext = collections.Counter(os.path.splitext(k)[1].lower() for k in sel)
    print('    by ext:', dict(ext.most_common()))
    sub = collections.Counter(k[len(pref):].split('/')[0] for k in sel)
    print('    top-level:', dict(sub.most_common(12)))
# top-level tree summary
top = collections.Counter()
topb = collections.Counter()
for k, v in files.items():
    parts = k.split('/')
    key = '/'.join(parts[:4]) if k.startswith('USRDIR/userdata/openmw/') else '/'.join(parts[:2])
    top[key] += 1
    topb[key] += size(v) or 0
for key in sorted(top):
    print(f'  {key}: {top[key]} files, {topb[key]} bytes')
for k in ('USRDIR/EBOOT.BIN', 'USRDIR/eh-tables.bin', 'PARAM.SFO'):
    print(k, json.dumps(files.get(k))[:200])
