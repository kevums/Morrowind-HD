import subprocess, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from control106 import *
tc = Path('/home/kevums/.local/ps3dev-gcc13-wp1064-os/ppu/bin')
od = next(p for p in tc.iterdir() if p.name.endswith('objdump'))
def dis(p):
    t = subprocess.run([od, '-d', '-C', '--no-show-raw-insn', str(p)], capture_output=True, text=True).stdout
    return t.splitlines()
folder, target, flags, env = place()
lib = trees.DIAG / 'v391-game-update/libopenmw-lib.a'
ref = folder / 'itemview-shipped.obj'
ref.write_bytes(subprocess.run([AR, 'p', lib, 'itemview.cpp.obj'], capture_output=True, check=True).stdout)
r = dis(ref)
print('shipped', len(r), trees.digest(ref)[:16])
s183 = trees.tree(183)[2]
s183 = [f.replace('tree-183', 'tree-56') for f in s183]
base = [f for f in flags if f != '-O3']
for label, use in (('56 -Os', [*flags, '-Os']), ('183 flags', [*s183, '-idirafter', str(UP), '-idirafter', MYGUI]),
                   ('56 no modulo -Os', [f for f in flags if f != '-fmodulo-sched'] + ['-Os']),
                   ('56 -O2', [*flags, '-O2']), ('56 -O1', [*flags, '-O1'])):
    try:
        got = trees.compile_one(folder, use, env, target, folder / 'try.obj')
    except SystemExit as e:
        print(label, 'does not compile:', str(e)[:300]); continue
    d = dis(folder / 'try.obj')
    same = sum(a.split('\t')[1:] == b.split('\t')[1:] for a, b in zip(r, d))
    print(label, got[:16], len(d), 'lines, equal in place', same, flush=True)
