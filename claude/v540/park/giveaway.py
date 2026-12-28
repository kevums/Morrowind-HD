"""Where do the game's own files give an item WITH A SCRIPT to somebody named, wherever that person is?   python -B claude/v540/park/giveaway.py

"name"->AddItem in dialogue results and scripts looks the person up everywhere (activeOnly = false) and ContainerStore::add puts the item's
script into the list of running scripts without asking whether the place is active. Together with cell parking that is the fault of v5.40's note.
Reads the content files of the emulator's game folder (read only).
"""
import re
import struct
from collections import defaultdict
from pathlib import Path

HOME = Path('openmw-ps3/reports/runtime/wp1711-v391-simulated-move-6411/portable/dev_hdd0/game/OMWP00010/USRDIR/userdata/openmw')
FILES = [HOME / 'owned-goty-v1/content' / n for n in ('Morrowind.esm', 'Tribunal.esm', 'Bloodmoon.esm')]
ITEMS = {b'ALCH', b'APPA', b'ARMO', b'BOOK', b'CLOT', b'INGR', b'LIGH', b'LOCK', b'MISC', b'PROB', b'REPA', b'WEAP'}


def records(b):
    i = 0
    while i + 16 <= len(b):
        n, s = b[i:i + 4], struct.unpack_from('<I', b, i + 4)[0]
        yield n, b[i + 16:i + 16 + s]
        i += 16 + s


def parts(b):
    i = 0
    while i + 8 <= len(b):
        n, s = b[i:i + 4], struct.unpack_from('<I', b, i + 4)[0]
        yield n, b[i + 8:i + 8 + s]
        i += 8 + s


text = lambda v: v.split(b'\0')[0].decode('cp1252')
scripted, sources, topic = {}, [], ''
people = set()
for path in FILES:
    for n, b in records(path.read_bytes()):
        p = list(parts(b)) if n in ITEMS or n in (b'SCPT', b'INFO', b'DIAL', b'NPC_', b'CREA', b'CONT') else []
        d = dict(reversed(p))
        if n in ITEMS:
            scripted[text(d[b'NAME']).lower()] = text(d[b'SCRI']).lower() if b'SCRI' in d else ''
        elif n in (b'NPC_', b'CREA', b'CONT'):
            people.add(text(d[b'NAME']).lower())
        elif n == b'DIAL':
            topic = text(d[b'NAME'])
        elif n == b'INFO' and b'BNAM' in d:
            sources.append((path.stem, 'dialogue ' + topic, d[b'BNAM'].decode('cp1252', 'replace')))
        elif n == b'SCPT':
            sources.append((path.stem, 'script ' + d[b'SCHD'][:32].split(b'\0')[0].decode('cp1252'), d.get(b'SCTX', b'').decode('cp1252', 'replace')))
print(len(scripted), 'items,', sum(1 for s in scripted.values() if s), 'with a script;', len(sources), 'dialogue results and scripts')
give = re.compile(r'^[ \t]*(?:"([^"\r\n]+)"|([\w\'\- ]+?))\s*->\s*AddItem[\s,]+(?:"([^"\r\n]+)"|([\w\'\-]+))', re.I | re.M)
found, everything = defaultdict(set), 0
for stem, where, body in sources:
    for m in give.finditer(re.sub(r';.*', '', body)):
        who, item = (m.group(1) or m.group(2)).strip().lower(), (m.group(3) or m.group(4)).lower()
        everything += 1
        if scripted.get(item) and who != 'player':
            found[(who, item, scripted[item])].add(f'{stem}: {where}')
print(everything, 'named AddItem in all;', len(found), 'different ones give an item with a script to somebody else than the player:')
for (who, item, script), places in sorted(found.items()):
    print(f'  {who} <- {item} ({script}) known={who in people}', '|', '; '.join(sorted(places))[:200])
