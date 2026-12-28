"""Stage the 5.38 mod payload: 5.37's exact files, two scripts of the inventory corrected.

  python -B claude/v538/mods/make538.py OUT      stage the payload into the new folder OUT
  python -B claude/v538/mods/make538.py --test   only these two files and the record about them may differ from 5.37

The correction is CHANGES in claude/v537/drop/fix.py: an item in the hand can be put down outside the own pack.
"""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OLD = HERE.parents[1] / 'v537'
sys.path.insert(0, str(OLD / 'mods'))
import make537

SCRIPTS = 'USRDIR/userdata/openmw/inventory-redone/content/scripts/inventoryextenderredone/ui/'
STAMP = 'USRDIR/userdata/openmw/inventory-redone/content/READY'
space = {}
exec(compile((OLD / 'drop/fix.py').read_text(encoding='utf-8'), 'fix.py', 'exec'), space)
CHANGES = {f'{SCRIPTS}{name}.lua': edits for name, edits in space['CHANGES'].items()}


def edits():
    files = make537.edits()
    for name, pairs in CHANGES.items():
        text = files[name].decode('utf-8')
        for old, new in pairs:
            assert text.count(old) == 1, (name, text.count(old), old)
            text = text.replace(old, new)
        files[name] = text.encode('utf-8')
    return files


def make(out):
    return make537.make536.make(out, edits())


def test():
    before, after = make537.make536.payload(make537.edits()), make537.make536.payload(edits())
    changed = {name for name in after if after[name] != before.get(name)}
    assert before.keys() == after.keys() and changed == {*CHANGES, STAMP}, changed
    print(len(after), 'files; differ from 5.37:', *sorted(changed), sep='\n  ')


if __name__ == '__main__':
    if sys.argv[1] == '--test':
        test()
    else:
        hashes, changed = make(sys.argv[1])
        print(sys.argv[1], len(hashes), 'files,', len(changed), 'differ from 5.35')
