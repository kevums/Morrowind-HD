"""What a save holds for one exterior cell: savecell.py FILE X Y"""
import struct
import sys
from pathlib import Path


def records(data):
    at = 0
    while at + 16 <= len(data):
        size = struct.unpack_from('<I', data, at + 4)[0]
        yield data[at:at + 4].decode('latin1'), data[at + 16:at + 16 + size]
        at += 16 + size


def subs(body):
    at = 0
    while at + 8 <= len(body):
        size = struct.unpack_from('<I', body, at + 4)[0]
        yield body[at:at + 4].decode('latin1'), body[at + 8:at + 8 + size]
        at += 8 + size

path, X, Y = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
shown = 0
for name, body in records(Path(path).read_bytes()):
    if name != 'CSTA':
        continue
    first = next(subs(body))
    raw = first[1]
    here = len(raw) >= 9 and struct.unpack_from('<ii', raw, len(raw) - 8) == (X, Y)
    if not here:
        continue
    print('cell', first[0], raw.hex(), len(body), 'bytes')
    ref, rows = None, []
    for sub, value in subs(body):
        if sub == 'FRMR':
            ref = dict(frmr=value.hex(), subs=[]); rows.append(ref)
        elif ref is not None:
            ref['subs'].append(sub)
            if sub == 'NAME': ref['name'] = value.decode('latin1').strip('\0')
            if sub == 'DATA' and len(value) == 24: ref['pos'] = tuple(round(v, 1) for v in struct.unpack('<6f', value)[:3])
            if sub == 'POS_' and len(value) >= 12: ref['pos'] = tuple(round(v, 1) for v in struct.unpack_from('<3f', value))
            if sub in ('SLSH', 'SLLO', 'SLFL') or sub.startswith('LOC'): ref.setdefault('locals', []).append((sub, len(value)))
    for r in rows:
        print('  ', r['frmr'], repr(r.get('name')), r.get('pos'), ' '.join(dict.fromkeys(r['subs']))[:150])
