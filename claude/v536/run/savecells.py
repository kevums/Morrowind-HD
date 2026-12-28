"""Lua scripts in the cells of a save: which cells carry a script that only a global script attaches, with or without data of its own.

  python -B claude/v536/run/savecells.py FILE [CUSTOM_ID]
"""
import struct
import sys
from collections import Counter
from pathlib import Path


def cells(path):
    data, at = Path(path).read_bytes(), 0
    while at + 16 <= len(data):
        name, size = data[at:at + 4], struct.unpack('<I', data[at + 4:at + 8])[0]
        if name == b'CSTA':
            yield data[at + 16:at + 16 + size]
        at += 16 + size


def subs(body):
    at = 0
    while at + 8 <= len(body):
        name, size = body[at:at + 4], struct.unpack('<I', body[at + 4:at + 8])[0]
        yield name.decode('latin1'), body[at + 8:at + 8 + size]
        at += 8 + size


def main(path, custom=None):
    ids, rows = Counter(), []
    for body in cells(path):
        label, scripts, last, refs, data = '', Counter(), None, 0, Counter()
        for name, value in subs(body):
            if name in ('SPAC', 'NAME', 'CSTN') and not label:
                label = value[:40].decode('latin1').strip('\0')
            if name in ('OBJE', 'FRMR', 'CREF'):
                refs += 1
            if name == 'LUAS':
                last = struct.unpack('<I', value[:4])[0] if len(value) == 4 else value.decode('latin1').strip('\0')
                scripts[last] += 1; ids[last] += 1
            elif name in ('LUAD', 'LUAT', 'LUAC'):
                data[last] += 1
        rows.append((label, len(body), scripts, data))
    print(Path(path).name, len(rows), 'cells; script ids:', ids.most_common(12))
    print('data by script id:', sum((r[3] for r in rows), Counter()).most_common(12))
    if custom is not None:
        carry = [r for r in rows if r[2][custom]]
        print('cells with script', custom, ':', len(carry), 'of them with data of that script:', sum(1 for r in carry if r[3][custom]),
              '; people with it', sum(r[2][custom] for r in carry), 'with data', sum(r[3][custom] for r in carry))
        for r in sorted(carry, key=lambda r: -r[2][custom])[:40]:
            print('   %-34r %6d bytes  people %3d  with data %3d' % (r[0][:32], r[1], r[2][custom], r[3][custom]))


main(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else None)
