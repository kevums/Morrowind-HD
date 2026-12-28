import json, sys, os, collections
DIAG = r"H:\OpenMW PS3\openmw-ps3\artifacts\diagnostics"
def load(n): return json.load(open(os.path.join(DIAG, n, 'result.json'), 'r', encoding='utf-8'))
a = load(sys.argv[1]); b = load(sys.argv[2])
fa, fb = a['unpacked']['files'], b['unpacked']['files']
for n, d in ((sys.argv[1], a), (sys.argv[2], b)):
    print(n, {k: d.get(k) for k in ('version', 'bytes', 'packaged_files', 'eboot_sha256', 'link', 'baseline', 'package_sha256')})
only_a = sorted(set(fa) - set(fb)); only_b = sorted(set(fb) - set(fa))
chg = sorted(k for k in set(fa) & set(fb) if fa[k] != fb[k])
print('files A', len(fa), 'B', len(fb), 'only A', len(only_a), 'only B', len(only_b), 'changed', len(chg))
def summarize(keys):
    c = collections.Counter('/'.join(k.split('/')[:4]) if k.startswith('USRDIR/userdata/openmw/') else '/'.join(k.split('/')[:2]) for k in keys)
    return dict(c)
print('only A by area:', summarize(only_a))
print('only B by area:', summarize(only_b))
print('changed:', chg)
print('only B list (non-mod):', [k for k in only_b if '/watercraft/' not in k and '/inventory-redone/' not in k])
print('only A list:', only_a[:60])
print('config A:', sorted(k for k in fa if k.startswith('USRDIR/config/')))
print('config B:', sorted(k for k in fb if k.startswith('USRDIR/config/')))
