"""Stage the 5.37 mod payload: 5.35's exact files, the ones edited for 5.36 over them, then the ones edited for 5.37.

  python -B claude/v537/mods/make537.py OUT      stage the payload into the new folder OUT
  python -B claude/v537/mods/make537.py --test   only the edited files and the records about them may differ from 5.36

base.json names the 5.35 file behind every file that is edited here for the first time ('new' for one 5.35 did not
have). Everything else, the records a mod folder carries about itself included, is done by claude/v536/mods/make.py.
"""
import importlib.util
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OLD = HERE.parents[1] / 'v536/mods'
FILES, RECORD = HERE / 'files', HERE / 'base.json'
spec = importlib.util.spec_from_file_location('make536', OLD / 'make.py')
make536 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(make536)
known536 = make536.record()


def own():
    return json.loads(RECORD.read_text()) if RECORD.exists() else {}


make536.record = lambda: {**known536, **own()}


def note(name):
    """Remember the 5.35 file behind NAME before it is edited for the first time."""
    if name in make536.record():
        return
    source = make536.BASE / name
    known = {**own(), name: make536.digest(source) if source.is_file() else 'new'}
    RECORD.write_text(json.dumps(known, indent=1, sort_keys=True) + '\n')


def text536(name):
    """The bytes of a file as 5.36 shipped it, None if it had none."""
    for root in (make536.FILES, make536.BASE):
        if (root / name).is_file():
            return (root / name).read_bytes()


def edits():
    return {p.relative_to(root).as_posix(): p.read_bytes()
            for root in (make536.FILES, FILES) for p in root.rglob('*') if p.is_file()}


def make(out):
    return make536.make(out, edits())


def test():
    before, after = make536.payload(None), make536.payload(edits())
    changed = {name for name in after if after[name] != before.get(name)}
    mine = {p.relative_to(FILES).as_posix() for p in FILES.rglob('*') if p.is_file()}
    records = {make536.PACKAGE, *(c + 'READY' for c in make536.CONTENTS)}
    assert mine <= changed and changed - mine <= records and before.keys() <= after.keys(), changed ^ mine
    print(len(after), 'files; differ from 5.36:', *sorted(n[len(make536.MODS):] for n in changed), sep='\n  ')


if __name__ == '__main__':
    if sys.argv[1] == '--test':
        test()
    else:
        hashes, changed = make(sys.argv[1])
        print(sys.argv[1], len(hashes), 'files,', len(changed), 'differ from 5.35')
