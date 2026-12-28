"""Which boats, chests and lanterns the boat mod itself knows in a save (its own saved data), beside boatthings.py, which lists what stands there.

    python -B claude/v540/park/fleetinsave.py SAVE...
"""
import struct
import sys
from pathlib import Path


def records(data, head=16):
    at = 0
    while at + head <= len(data):
        size = struct.unpack_from('<I', data, at + 4)[0]
        yield data[at:at + 4], data[at + head:at + head + size]
        at += head + size


class Reader:
    def __init__(self, data):
        self.data, self.at = data, 1            # one byte of format version

    def take(self, n):
        value = self.data[self.at:self.at + n]
        if len(value) != n: raise ValueError('short')
        self.at += n
        return value

    def value(self):
        kind = self.take(1)[0]
        if kind & 0xc0:
            if kind & 0x80: size, name = (kind >> 3) & 15, (kind & 7) + 1
            else: name, size = (kind & 63) + 1, struct.unpack('<I', self.take(4))[0]
            name = self.take(name).decode()
            body = self.take(size)
            if name == 'o' or size == 8: return ('object', body.hex())
            return (name, body.hex())
        if kind & 0x20: return self.take(kind & 31).decode('utf-8', 'replace')
        if kind == 0: return struct.unpack('<d', self.take(8))[0]
        if kind == 1: return self.take(struct.unpack('<I', self.take(4))[0]).decode('utf-8', 'replace')
        if kind == 2: return self.take(1) != b'\0'
        if kind == 3:
            out = {}
            while self.data[self.at] != 4:
                key = self.value()
                out[key if not isinstance(key, dict) else str(key)] = self.value()
            self.at += 1
            return out
        size = {0x10: 2, 0x11: 3, 0x12: 12, 0x13: 4, 0x14: 4, 0x15: 4}[kind]
        return struct.unpack(f'<{size}d', self.take(size * 8))


def number(value):
    return value[1] if isinstance(value, tuple) else value


if __name__ == '__main__':
    for path in sys.argv[1:]:
        for name, body in records(Path(path).read_bytes()):
            if name != b'LUAM': continue
            for sub, value in records(body, 8):
                if sub != b'LUAD' or b'fleet' not in value: continue
                try: data = Reader(value).value()
                except Exception as error: print(path, 'unreadable', error); continue
                if not isinstance(data, dict) or 'fleet' not in data: continue
                print(f"== {Path(path).name}: helm model {data.get('model')} boat {number(data.get('boat'))} riding {data.get('riding')}")
                for key, slot in data['fleet'].items():
                    cargo = {k: number(v.get('object')) for k, v in (slot.get('cargoItems') or {}).items()}
                    lamps = {k: number(v.get('object')) if isinstance(v, dict) else v for k, v in (slot.get('lightItems') or {}).items()}
                    print(f"   {key}: boat {number(slot.get('boat'))} placed {slot.get('placed')} chests {cargo} lanterns {lamps}")
