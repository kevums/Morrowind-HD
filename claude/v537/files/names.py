"""The names of all files that the game's list holds, as far as this PC has them: the three BSA archives and the loose files of the
emulator's game folder. One line each: ARCHIVE<TAB>name as the archive spells it. Writes names.txt."""
import os
import struct
from pathlib import Path

HERE = Path(__file__).resolve().parent
WORK = HERE.parents[2]
DATA = WORK / 'Morrowind/Data Files'
USR = WORK / 'openmw-ps3/reports/runtime/wp1711-v391-simulated-move-6411/portable/dev_hdd0/game/OMWP00010/USRDIR'


def bsa(path):
    with path.open('rb') as f:
        version, hashes, count = struct.unpack('<III', f.read(12))
        assert version == 0x100
        f.read(8 * count)
        offsets = struct.unpack(f'<{count}I', f.read(4 * count))
        names = f.read(hashes - 12 * count)
    return [names[o:names.index(b'\0', o)].decode('latin-1') for o in offsets]


rows = []
for name in ('Morrowind', 'Tribunal', 'Bloodmoon'):
    rows += [(name, n) for n in bsa(DATA / (name + '.bsa'))]
for folder in (USR / 'openmw/resources/vfs-mw', USR / 'openmw/resources/vfs', USR / 'userdata/openmw', DATA):
    if folder.is_dir():
        for base, _, files in os.walk(folder):
            for file in files:
                rows.append((folder.name.replace(' ', '_'), os.path.relpath(os.path.join(base, file), folder)))
(HERE / 'names.txt').write_text('\n'.join('\t'.join(r) for r in rows) + '\n', encoding='utf-8', newline='\n')
print(len(rows), {k: sum(r[0] == k for r in rows) for k in dict.fromkeys(r[0] for r in rows)})
