"""Which people to look at so that every outfit piece, head, hair and race of the game is seen at least once.

python -B claude/v536/pose/outfits.py [DATA FILES]  ->  claude/v536/pose/outfits.json: {"people": [...], "creatures": [...]}

Reads the owner's Morrowind.esm, Tribunal.esm and Bloodmoon.esm (records NPC_, CREA, ARMO, CLOT); nothing is copied out of them
but record names.
"""
import json
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]


def records(path):
    data = path.read_bytes()
    at = 0
    while at < len(data):
        kind, size = data[at:at + 4], struct.unpack_from('<I', data, at + 4)[0]
        if kind in (b'NPC_', b'CREA', b'ARMO', b'CLOT'):
            body, place, subs = data[at + 16:at + 16 + size], 0, []
            while place < len(body):
                name, length = body[place:place + 4], struct.unpack_from('<I', body, place + 4)[0]
                subs.append((name, body[place + 8:place + 8 + length]))
                place += 8 + length
            yield kind.decode(), subs
        at += 16 + size


def text(raw):
    return raw.split(b'\0')[0].decode('cp1252').lower()


def main():
    folder = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / 'Morrowind/Data Files'
    people, creatures, worn = {}, {}, set()
    for name in ('Morrowind.esm', 'Tribunal.esm', 'Bloodmoon.esm'):
        for kind, subs in records(folder / name):
            fields = dict(reversed(subs))
            ident = text(fields[b'NAME'])
            if kind in ('ARMO', 'CLOT'):
                worn.add(ident)
            elif kind == 'CREA':
                creatures[ident] = text(fields.get(b'MODL', b''))
            else:
                flags = struct.unpack_from('<I', fields.get(b'FLAG', b'\0\0\0\0'))[0]
                sex = 'f' if flags & 1 else 'm'
                items = {text(raw[4:]) for tag, raw in subs if tag == b'NPCO'}
                people[ident] = (text(fields.get(b'RNAM', b'')), sex, text(fields.get(b'BNAM', b'')), text(fields.get(b'KNAM', b'')), items)
    people.pop('player', None)
    want = {}
    for ident, (race, sex, head, hair, items) in people.items():
        want[ident] = {('race', race, sex), ('head', head), ('hair', hair)} | {('item', sex, one) for one in items if one in worn}
    left, chosen = set().union(*want.values()), []
    while left:
        best = max(want, key=lambda ident: (len(want[ident] & left), ident))
        chosen.append(best)
        left -= want[best]
    models, some = set(), []
    for ident, model in creatures.items():
        if model not in models:
            models.add(model)
            some.append(ident)
    out = ROOT / 'claude/v536/pose/outfits.json'
    out.write_text(json.dumps(dict(people=chosen, creatures=some), indent=0), newline='\n')
    print(len(people), 'people,', len(chosen), 'chosen;', len(creatures), 'creatures,', len(some), 'models')


main()
