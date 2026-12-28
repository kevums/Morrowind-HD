"""Stage the 5.36 mod payload: 5.35's exact files with the edited ones from mods/files laid over them.

  python -B claude/v536/mods/make.py --take PATH...   start an edit: copy a 5.35 file (path from USRDIR/) into mods/files
  python -B claude/v536/mods/make.py OUT              stage the payload into the new folder OUT

mods/base.json names the 5.35 file every edit replaces ('new' for a file 5.35 did not have). The two records a mod
folder carries about itself (watercraft/content/package-manifest.json and each READY stamp) are written anew, exactly
as Codex's payload.stage and tide535.flow write them; without edits the result equals 5.35 byte for byte.
"""
from hashlib import sha256
import json
from pathlib import Path
import shutil
import sys

HERE = Path(__file__).resolve().parent
BASE = HERE.parent / 'work/stage535'
FILES = HERE / 'files'
RECORD = HERE / 'base.json'
MODS = 'USRDIR/userdata/openmw/'
PACKAGE = MODS + 'watercraft/content/package-manifest.json'
CONTENTS = [MODS + name + '/content/' for name in ('inventory-redone', 'watercraft')]


def digest(data):
    return sha256(data if isinstance(data, bytes) else Path(data).read_bytes()).hexdigest()


def record():
    return json.loads(RECORD.read_text()) if RECORD.exists() else {}


def take(paths):
    known = record()
    for name in paths:
        source, target = BASE / name, FILES / name
        assert not target.exists(), target
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, target)
        known[name] = digest(source)
    RECORD.write_text(json.dumps(known, indent=1, sort_keys=True) + '\n')


def payload(edits=None):
    """{path: bytes} of the whole payload. edits: {path: bytes}; default the files under mods/files."""
    files = {p.relative_to(BASE).as_posix(): p.read_bytes() for p in sorted(BASE.rglob('*'))
             if p.is_file() and p != BASE / 'manifest.json'}
    known = record()
    if edits is None:
        edits = {p.relative_to(FILES).as_posix(): p.read_bytes() for p in FILES.rglob('*') if p.is_file()}
    for name, data in edits.items():
        assert name != PACKAGE and not name.endswith('/READY'), name
        assert known[name] == (digest(files[name]) if name in files else 'new'), name
        files[name] = data
    boat = CONTENTS[1]
    package = json.loads(files[PACKAGE])
    package['files'] = {name[len(boat):]: dict(bytes=len(data), sha256=digest(data).upper())
                        for name, data in sorted(files.items(), key=lambda item: order(package['files'], item[0][len(boat):]))
                        if name.startswith(boat) and name not in (PACKAGE, boat + 'READY')}
    files[PACKAGE] = (json.dumps(package, indent=2) + '\n').encode()
    for content in CONTENTS:
        hashes = {name[len(content):]: digest(data) for name, data in files.items()
                  if name.startswith(content) and name != content + 'READY'}
        text = json.dumps(hashes, sort_keys=True, separators=(',', ':')) + '\n'
        files[content + 'READY'] = (digest(text.encode()) + '\n').encode()
    return files


def order(before, name):
    """Keep the record's own order; a new file goes to the end."""
    names = list(before)
    return (names.index(name), '') if name in before else (len(names), name)


def make(out, edits=None):
    out = Path(out).resolve()
    assert not out.exists(), out
    files = payload(edits)
    for name, data in files.items():
        target = out / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
    changed = sorted(name for name, data in files.items()
                     if not (BASE / name).is_file() or (BASE / name).read_bytes() != data)
    return {name: digest(data) for name, data in files.items()}, changed


def test():
    """No edits: byte for byte 5.35. With the edits: only they and the records about them differ."""
    plain = payload({})
    for name, data in plain.items():
        assert data == (BASE / name).read_bytes(), name
    edited = payload()
    names = {name for name in edited if edited[name] != plain.get(name)}
    mine = {p.relative_to(FILES).as_posix() for p in FILES.rglob('*') if p.is_file()}
    assert mine <= names and names - mine <= {PACKAGE, *(c + 'READY' for c in CONTENTS)}, names ^ mine
    print('5.35 reproduced:', len(plain), 'files; edited now:', sorted(name[len(MODS):] for name in names))


if __name__ == '__main__':
    if sys.argv[1] == '--take':
        take(sys.argv[2:])
    elif sys.argv[1] == '--test':
        test()
    else:
        hashes, changed = make(sys.argv[1])
        print(sys.argv[1], len(hashes), 'files,', len(changed), 'differ from 5.35')
