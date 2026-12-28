"""The released data tree: which stage folder each shipped file comes from (last stage wins), checked by hash.
  python -B claude/v536/run/shipped.py [REGEX]          prints name, hash, source
Import: shipped.source(name) -> Path of the file as released in 5.35."""
from hashlib import sha256
from pathlib import Path
import json
import re
import sys

WORK = Path(__file__).resolve().parents[3]
CLAUDE = WORK / 'claude'
RECEIPT = WORK / 'openmw-ps3/artifacts/diagnostics/splitscreen-mp-package-tide535a/result.json'
FILES = json.loads(RECEIPT.read_text())['unpacked']['files']


def stages():
    sys.path.insert(0, str(CLAUDE / 'v496'))
    from release497 import r493
    names = ('v494/stage', 'v496/stage', 'v501/stage', 'v516/release/stage', 'v517/weather/stage', 'v518/release/stage',
             'v519/release/stage', 'v520/release/stage')
    return (*map(Path, r493.STAGES), *(CLAUDE / n for n in names))


# Two files the packager takes from elsewhere.
LOOSE = {'smoothmovement.lua': CLAUDE / 'luasync'}


def source(name, folders=[]):
    if not folders:
        folders.extend((WORK / 'openmw-ps3/overlays/ps3/v406-controls-assets', *stages()))
    loose = LOOSE.get(name.rsplit('/', 1)[-1])
    if loose:
        path = loose / name.rsplit('/', 1)[-1]
        assert sha256(path.read_bytes()).hexdigest() == FILES[name]
        return path
    for folder in reversed(folders):
        path = folder / name
        if path.is_file() and sha256(path.read_bytes()).hexdigest() == FILES[name]:
            return path
    raise KeyError(name)


if __name__ == '__main__':
    want = re.compile(sys.argv[1] if len(sys.argv) > 1 else r'vfs/scripts/omw/')
    for name, h in sorted(FILES.items()):
        if want.search(name):
            try:
                print(name, h[:16], source(name).relative_to(WORK).as_posix())
            except KeyError:
                print(name, h[:16], 'NOT IN A STAGE FOLDER')
