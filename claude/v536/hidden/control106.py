"""Does itemview.cpp compiled in the tree of member 56 (same folder and target) give the shipped member 106? (WSL)"""
import subprocess
import sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'build'))
import trees

AR = '/home/kevums/.local/ps3dev-gcc13-wp1064-os/ppu/bin/ppu-ar'
MYGUI = '/home/kevums/.cache/openmw-ps3/wp485-mygui-minimal-toc/source/mygui-MyGUI3.4.3/MyGUIEngine/include'
UP = trees.ROOT / 'upstream/openmw'


def shipped(index, name):
    lib = trees.DIAG / 'v391-game-update/libopenmw-lib.a'
    names = subprocess.run([AR, 't', lib], capture_output=True, text=True, check=True).stdout.split()
    assert names[index] == name and names.count(name) == 1, (names[index], names.count(name))
    from hashlib import sha256
    return sha256(subprocess.run([AR, 'p', lib, name], capture_output=True, check=True).stdout).hexdigest()


def place():
    """(folder, file for itemview.cpp, flags, env): the tree of member 56 with the headers it did not need itself."""
    folder, source, flags, env, _, _ = trees.tree(56)
    for part in ('apps/openmw/mwgui', 'apps/openmw/mwworld', 'apps/openmw/mwbase'):
        for header in (UP / part).glob('*.hpp'):
            target = folder / part / header.name
            if not target.exists():
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(header.read_bytes().replace(b'\r\n', b'\n'))
                added.append(part + '/' + header.name)
    return folder, source.parent / 'itemview.cpp', [*flags, '-idirafter', str(UP), '-idirafter', MYGUI], env


added = []
if __name__ == '__main__':
    want = shipped(106, 'itemview.cpp.obj')
    folder, target, flags, env = place()
    target.write_bytes((UP / 'apps/openmw/mwgui/itemview.cpp').read_bytes().replace(b'\r\n', b'\n'))
    print('added', len(added), 'headers;', [f for f in flags if f.startswith(('-O', '-m'))])
    for change in ((), ('-Os',), ('-O2',), ('-O3',)):
        got = trees.compile_one(folder, flags, env, target, folder / 'itemview.obj', change)
        print(change, got[:16], 'shipped', want[:16], 'SAME' if got == want else 'different', flush=True)
        if got == want:
            break
