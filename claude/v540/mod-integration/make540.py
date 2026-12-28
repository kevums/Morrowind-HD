"""Stage the 5.40 mod payload: 5.39's exact files with the boats' changes (claude/v540/boats) and the stamps that follow from them.

  python -B claude/v540/mods/make540.py --test   only these files may differ from 5.39
"""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parents[1] / 'v539/mods'), str(HERE.parent / 'boats')]
import boats
import make539

make536 = make539.make536
known539 = make536.record
STAMPS = [make536.PACKAGE, boats.BASE + 'READY']
NAMES = sorted([boats.BASE + name for name in (*boats.CHANGES, *boats.NEW)])
CHANGED = sorted(NAMES + STAMPS)


def record():
    """The 5.35 file behind every file that was never changed before."""
    known = known539()
    for name in NAMES:
        source = make536.BASE / name
        known.setdefault(name, make536.digest(source) if source.is_file() else 'new')
    return known


make536.record = record


def edits():
    files, whole = make539.edits(), make536.payload(make539.edits())
    files.update({name: text.encode('utf-8') for name, text in boats.edited(lambda n: whole[n].decode('utf-8')).items()})
    return files


def make(out):
    return make536.make(out, edits())


if __name__ == '__main__':
    assert sys.argv[1] == '--test'
    before, after = make536.payload(make539.edits()), make536.payload(edits())
    changed = sorted(name for name in after if after[name] != before.get(name))
    assert before.keys() <= after.keys() and changed == CHANGED, changed
    assert after.keys() - before.keys() == {boats.BASE + name for name in boats.NEW}
    print(len(after), 'files; differ from 5.39:', *changed, sep='\n  ')
