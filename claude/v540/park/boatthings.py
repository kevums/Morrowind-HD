"""What stands at a boat in a save: boats, and everything made by a script (storage chests, lanterns) with its place seen from the boat.

    python -B claude/v540/park/boatthings.py SAVE...
"""
import math
import struct
import sys
from collections import Counter
from pathlib import Path


def records(data, head=16):
    at = 0
    while at + head <= len(data):
        size = struct.unpack_from('<I', data, at + 4)[0]
        yield data[at:at + 4], data[at + head:at + head + size]
        at += head + size


for path in sys.argv[1:]:
    data = Path(path).read_bytes()
    made, cells = {}, []
    for name, body in records(data):
        if name in (b'CONT', b'LIGH', b'ACTI', b'NPC_', b'MISC', b'STAT'):
            sub = dict(reversed(list(records(body, 8))))
            made[sub.get(b'NAME', b'')] = (name.decode(), sub.get(b'FNAM', b'').split(b'\0')[0].decode('cp1252', 'replace'), sub.get(b'SCRI', b'').strip(b'\0').decode('cp1252', 'replace'))
        if name == b'CSTA':
            rows, ref, first = [], None, None
            for sub, value in records(body, 8):
                first = first or value
                if sub == b'FRMR':
                    ref = dict(frmr=value.hex(), items=0, subs=[])
                    rows.append(ref)
                elif ref is not None:
                    ref['subs'].append(sub)
                    if sub == b'NAME' and 'name' not in ref: ref['name'] = value
                    if sub == b'DATA' and len(value) == 24 and 'pos' not in ref: ref['pos'] = struct.unpack('<6f', value)
                    if sub == b'COUN' : ref['count'] = struct.unpack('<i', value[:4])[0]
            cells.append((first, rows))
    print(f'== {path}: {len(cells)} places, {len(made)} records made by scripts, of these containers {sum(1 for v in made.values() if v[0] == "CONT")}, lights {sum(1 for v in made.values() if v[0] == "LIGH")}')
    for first, rows in cells:
        boats = [r for r in rows if b'WC_Boat' in r.get('name', b'') and 'pos' in r]
        things = [r for r in rows if r.get('name') in made and 'pos' in r]
        if not boats and not any(made[r['name']][2].lower().startswith('wc_') for r in things):
            continue
        print('  place', first.hex()[:40], 'boats', [(b['name'][1:].decode('cp1252'), *(round(v) for v in b['pos'][:3])) for b in boats])
        for r in things:
            kind, label, script = made[r['name']]
            near = min(boats, key=lambda b: math.dist(b['pos'][:3], r['pos'][:3]), default=None)
            where = [round(a - b, 1) for a, b in zip(r['pos'][:3], near['pos'][:3])] if near else [round(v) for v in r['pos'][:3]]
            print(f"    {kind} {label!r} script {script} number {r['frmr']} count {r.get('count', 1)} from the boat {where}")
