"""Where the watercraft mod's own content file moors its boats: area, boat, lantern."""
import json
import struct
from collections import Counter, defaultdict
from pathlib import Path

W = Path('claude/v536/work/stage535/USRDIR/userdata/openmw/watercraft/content')


def recs(b):
    i = 0
    while i + 16 <= len(b):
        n, s = b[i:i+4], struct.unpack_from('<I', b, i+4)[0]
        yield n, b[i+16:i+16+s]; i += 16 + s


def subs(b):
    i = 0
    while i + 8 <= len(b):
        n, s = b[i:i+4], struct.unpack_from('<I', b, i+4)[0]
        yield n, b[i+8:i+8+s]; i += 8 + s


text = lambda v: v.rstrip(b'\0').decode('latin1')
lamps = {}
for p in W.glob('boats/*.json'):
    d = json.loads(p.read_text(encoding='utf-8')); lamps[d['activatorId'].lower()] = (p.stem, len(d.get('lights', [])))
esp = (W / 'Watercraft.esp').read_bytes()
kinds, cells = Counter(), defaultdict(list)
for n, b in recs(esp):
    kinds[n.decode()] += 1
    if n != b'CELL': continue
    name, grid, ref = '', None, None
    for k, v in subs(b):
        if k == b'FRMR': ref = {}; cells[(name, grid)].append(ref)
        elif ref is None and k == b'NAME': name = text(v)
        elif ref is None and k == b'DATA': f, x, y = struct.unpack('<Iii', v[:12]); grid = None if f & 1 else (x, y)
        elif ref is not None and k == b'NAME': ref['id'] = text(v).lower()
        elif ref is not None and k == b'DATA' and len(v) == 24: ref['pos'] = tuple(round(q) for q in struct.unpack('<3f', v[:12]))
print(dict(kinds))
total, lit = Counter(), 0
for (name, grid), refs in sorted(cells.items(), key=lambda c: str(c)):
    for r in refs:
        if r.get('id') in lamps:
            boat, n = lamps[r['id']]; total[boat] += 1; lit += n > 0
            print(f'{name or "-":28} {str(grid):12} {boat:16} lanterns {n} {r.get("pos")}')
print(dict(total), 'with lanterns', lit)
