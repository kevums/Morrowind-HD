"""What a save consists of: bytes per record type, and the largest records. python -B claude/v536/run/savesizes.py FILE [FILE2]"""
import struct
import sys
from pathlib import Path


def records(path):
    data, at, out = Path(path).read_bytes(), 0, []
    while at + 16 <= len(data):
        name, size = data[at:at + 4], struct.unpack('<I', data[at + 4:at + 8])[0]
        out.append((name.decode('latin1'), size, at))
        at += 16 + size
    return data, out


def table(path):
    data, rec = records(path)
    sums = {}
    for n, s, _ in rec:
        c = sums.setdefault(n, [0, 0]); c[0] += 1; c[1] += s
    return data, rec, sums


def main(files):
    tables = [table(f) for f in files]
    names = sorted({n for t in tables for n in t[2]}, key=lambda n: -max(t[2].get(n, (0, 0))[1] for t in tables))
    for f, t in zip(files, tables):
        print(Path(f).name, len(t[0]), 'bytes', len(t[1]), 'records')
    for n in names[:14]:
        print('  %s ' % n, '   '.join('%6d x %8d bytes' % tuple(t[2].get(n, (0, 0))) for t in tables))


main(sys.argv[1:])
