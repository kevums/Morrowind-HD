"""Does vfsbindings.cpp come back with the flags recorded for its neighbour corebindings.cpp? (WSL)"""
import shutil, sys, os
from hashlib import sha256
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'build'))
import trees, component
sys.path.insert(0, str(trees.ROOT / 'tools'))
from reproduce_native_link_wp1316 import archive_members
rows = archive_members(trees.DIAG / 'v391-game-update/libopenmw-lib.a')
index = next(i for i, (n, h) in enumerate(rows) if n == 'vfsbindings.cpp.obj')
print('member', index, rows[index][1])
folder, source, flags, env, row, raw = trees.tree(183)
print([f for f in flags if f.startswith(('-O', '-m', '-f', '-std', '-g', '-W'))])
up = trees.ROOT / 'upstream/openmw/apps/openmw/mwlua'
work = folder / 'vfs-try'
target = source.parent / 'vfsbindings.cpp'
target.write_bytes((up / 'vfsbindings.cpp').read_bytes().replace(b'\r\n', b'\n'))
for n in ('vfsbindings.hpp',):
    if not (source.parent / n).exists():
        (source.parent / n).write_bytes((up / n).read_bytes().replace(b'\r\n', b'\n'))
extra = ['-idirafter', str(trees.ROOT / 'upstream/openmw')]
for opt in ('-Os', '-O3', '-O2'):
    f = [opt if x in ('-Os', '-O3', '-O2') else x for x in flags]
    try:
        got = trees.compile_one(folder, f, env, target, folder / 'vfs-try.obj', extra)
    except SystemExit as e:
        print(opt, str(e)[:1500]); break
    print(opt, got, 'SAME' if got == rows[index][1] else 'different', flush=True)
