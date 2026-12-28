"""How many animation keys repeat both neighbours: python -B count.py [NAME_PART...]   (reads the owner's own game archives)

Reads .kf files (NIF 4.0.0.2) from the three archives, from Data Files and from the boat mod. A key is spare when the key before and
the key after it hold bitwise the same value: linear interpolation gives that value all along the stretch without it.
"""
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
DATA = ROOT / 'Morrowind/Data Files'


def archive(path):
    raw = path.read_bytes()
    version, hashes, count = struct.unpack_from('<III', raw)
    assert version == 0x100, path
    sizes = struct.unpack_from('<%dI' % (count * 2), raw, 12)
    names = struct.unpack_from('<%dI' % count, raw, 12 + count * 8)
    text, base = 12 + count * 12, 12 + hashes + count * 8
    for i in range(count):
        end = raw.index(b'\0', text + names[i])
        name = raw[text + names[i]:end].decode('latin1').lower()
        yield name, raw[base + sizes[2 * i + 1]:base + sizes[2 * i + 1] + sizes[2 * i]]


class Reader:
    def __init__(self, raw):
        self.raw, self.at = raw, 0

    def u32(self):
        v, = struct.unpack_from('<I', self.raw, self.at)
        self.at += 4
        return v

    def text(self):
        n = self.u32()
        v = self.raw[self.at:self.at + n].decode('latin1')
        self.at += n
        return v

    def skip(self, n):
        self.at += n


def keys(r, count, kind, width):
    """[(time, value bytes)] of a key group."""
    extra = {1: 0, 2: 2 * width, 3: 12, 5: 0}[kind] if width != 16 else {1: 0, 2: 0, 3: 12, 5: 0}[kind]
    size = 4 + width + extra
    out = [(r.raw[r.at + i * size:r.at + i * size + 4], r.raw[r.at + i * size + 4:r.at + i * size + 4 + width]) for i in range(count)]
    r.skip(count * size)
    return out


def spare(group):
    v = [value for _, value in group]
    return sum(1 for i in range(1, len(v) - 1) if v[i - 1] == v[i] == v[i + 1])


def parse(raw):
    r = Reader(raw)
    r.at = raw.index(b'\n') + 1
    assert r.u32() == 0x04000002
    out = []
    for _ in range(r.u32()):
        kind = r.text()
        if kind == 'NiSequenceStreamHelper':
            r.text(); r.skip(8)
        elif kind == 'NiTextKeyExtraData':
            r.skip(8)
            for _ in range(r.u32()):
                r.skip(4); r.text()
        elif kind == 'NiStringExtraData':
            r.skip(8); r.text()
        elif kind == 'NiKeyframeController':
            r.skip(4 + 2 + 16 + 4 + 4)
        elif kind == 'NiKeyframeData':
            n = r.u32()
            if n:
                t = r.u32()
                if t == 4:
                    r.skip(4)
                    for axis in range(3):
                        m = r.u32()
                        if m:
                            out.append(('axis', keys(r, m, r.u32(), 4)))
                else:
                    out.append(('turn%d' % t, keys(r, n, t, 16)))
            n = r.u32()
            if n:
                t = r.u32()
                out.append(('place%d' % t, keys(r, n, t, 12)))
            n = r.u32()
            if n:
                t = r.u32()
                out.append(('scale%d' % t, keys(r, n, t, 4)))
        else:
            raise ValueError(kind)
    return out


BYTES = dict(turn=20, place=16, scale=8, axis=8)   # in memory: time and value

if __name__ == '__main__':
    files = {}
    for name in ('Morrowind.bsa', 'Tribunal.bsa', 'Bloodmoon.bsa'):
        files.update({k: v for k, v in archive(DATA / name) if k.endswith('.kf')})
    files.update({p.relative_to(DATA).as_posix().lower().replace('/', '\\'): p.read_bytes() for p in (DATA / 'Meshes').rglob('*.[kK][fF]')} if (DATA / 'Meshes').is_dir() else {})
    boat = ROOT / 'claude/v536/work/stage535/USRDIR/userdata/openmw/watercraft/content'
    files.update({'boat: ' + p.relative_to(boat).as_posix().lower(): p.read_bytes() for p in (boat / 'Animations').rglob('*.kf')})
    total, rows = [0, 0], []
    for name, raw in sorted(files.items()):
        if sys.argv[1:] and not any(a.lower() in name for a in sys.argv[1:]):
            continue
        try:
            groups = parse(raw)
        except Exception as error:
            print('not read:', name, repr(error)[:80])
            continue
        size = sum(BYTES[k.rstrip('12345')] * len(g) for k, g in groups)
        less = sum(BYTES[k.rstrip('12345')] * spare(g) for k, g in groups)
        rows.append((less, size, name, sum(len(g) for _, g in groups)))
        total[0] += size
        total[1] += less
    for less, size, name, n in sorted(rows, reverse=True)[:45]:
        print('%8.1f KiB, spare %7.1f KiB = %3.0f %%  %6d keys  %s' % (size / 1024, less / 1024, 100 * less / max(1, size), n, name))
    print('all %d files: %.2f MiB, spare %.2f MiB' % (len(rows), total[0] / 2**20, total[1] / 2**20))
