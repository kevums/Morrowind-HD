"""The triangles of a Morrowind NIF's shapes, for the host benchmark of the hull check (dense.cpp): python -B nif_faces.py FILE.nif OUT.txt
Reads every NiTriShapeData block by its name (NIF 4.0.0.2); node transforms are not applied (the boats' shapes have none worth the trouble)."""
import re
import struct
import sys
from pathlib import Path


def shapes(data):
    out = []
    for m in re.finditer(rb'\x0e\x00\x00\x00NiTriShapeData', data):
        at = m.end()
        count, has = struct.unpack_from('<HI', data, at); at += 6
        points = [struct.unpack_from('<3f', data, at + 12 * i) for i in range(count)] if has else []
        at += 12 * count if has else 0
        has, = struct.unpack_from('<I', data, at); at += 4 + (12 * count if has else 0)
        at += 16                                                   # centre, radius
        has, = struct.unpack_from('<I', data, at); at += 4 + (16 * count if has else 0)
        sets, has = struct.unpack_from('<HI', data, at); at += 6 + 8 * count * (sets & 63 if has else 0)
        faces, corners = struct.unpack_from('<HI', data, at); at += 6
        assert corners == 3 * faces, (faces, corners)
        out.append((points, [struct.unpack_from('<3H', data, at + 6 * i) for i in range(faces)]))
    return out


if __name__ == '__main__':
    data = Path(sys.argv[1]).read_bytes()
    found = shapes(data)
    for points, faces in found:
        lo = [min(p[i] for p in points) for i in range(3)]; hi = [max(p[i] for p in points) for i in range(3)]
        print(len(points), 'points', len(faces), 'triangles', ['%.0f..%.0f' % v for v in zip(lo, hi)])
    if len(sys.argv) > 2:
        pick = [int(x) for x in sys.argv[3:]] or range(len(found))
        with open(sys.argv[2], 'w', newline='\n') as out:
            for n in pick:
                points, faces = found[n]
                for f in faces:
                    out.write(' '.join('%r %r %r' % points[k] for k in f) + '\n')
