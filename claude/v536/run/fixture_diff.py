"""Which files of a released package differ from (or are missing in) the emulator's game folder.
  python -B claude/v536/run/fixture_diff.py [RECEIPT_FOLDER]"""
from hashlib import sha256
from pathlib import Path
import json
import sys

WORK = Path(__file__).resolve().parents[3]
GAME = WORK / 'openmw-ps3/reports/runtime/wp1711-v391-simulated-move-6411/portable/dev_hdd0/game/OMWP00010'
receipt = WORK / 'openmw-ps3/artifacts/diagnostics' / (sys.argv[1] if len(sys.argv) > 1 else 'splitscreen-mp-package-tide535a')
files = json.loads((receipt / 'result.json').read_text())['unpacked']['files']
rows = {'missing': [], 'different': [], 'same': []}
for name, want in files.items():
    path = GAME / name
    if not path.is_file():
        rows['missing'].append(name)
        continue
    h = sha256()
    with path.open('rb') as f:
        for block in iter(lambda: f.read(1 << 22), b''):
            h.update(block)
    rows['same' if h.hexdigest() == want else 'different'].append(name)
for kind in ('different', 'missing'):
    print(kind, len(rows[kind]))
    folders = {}
    for name in rows[kind]:
        folder, _, leaf = name.rpartition('/')
        folders.setdefault(folder, []).append(leaf)
    for folder, names in sorted(folders.items()):
        print('  ', folder, len(names), ' '.join(sorted(names)[:6]) + (' …' if len(names) > 6 else ''))
print('same', len(rows['same']))
