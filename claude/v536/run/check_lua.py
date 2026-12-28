"""Compile every Lua file of an instrumented copy on the host (syntax only)."""
from pathlib import Path
import sys
import tempfile
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / 'mods'), str(HERE.parents[2] / 'splitscreen/perf/lab')]
import make, plans, probe
from wake.test import parse
with tempfile.TemporaryDirectory() as folder:
    root = Path(folder) / 'mods'
    make.make(root)
    content = root / 'USRDIR/userdata/openmw/watercraft/content'
    probe.instrument(content, plans.ride())
    probe.inventory(root / 'USRDIR/userdata/openmw/inventory-redone/content', plans.pack())
    n = 0
    for path in sorted(root.rglob('*.lua')):
        parse(path.name, path.read_bytes())
        n += 1
    print('compiled', n, 'Lua files;', (content / 'Watercraft.omwscripts').read_text().splitlines()[-2:])
