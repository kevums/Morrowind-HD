"""Stage the 5.39 mod payload: 5.38's exact files, five files of the inventory changed by claude/v539/drink (and their stamp).

  python -B claude/v539/mods/make539.py --test   only these files may differ from 5.38
"""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parents[1] / 'v538/mods'), str(HERE.parent / 'drink')]
import drink
import make538

make536 = make538.make537.make536
STAMP = make538.STAMP
# the 5.35 file behind the one script that was never changed before
FIRST = {drink.BASE + drink.S + 'global.lua': '5f7381dbf92f814925962d729edb09f6fc33fc035cb8cc09d45e58c414d5002d'}
known538 = make536.record
make536.record = lambda: {**known538(), **FIRST}
CHANGED = sorted([drink.BASE + name for name in drink.CHANGES] + [STAMP])


def edits():
    files, whole = make538.edits(), make536.payload(make538.edits())
    files.update({name: text.encode('utf-8') for name, text in drink.edited(lambda n: whole[n].decode('utf-8')).items()})
    return files


def make(out):
    return make536.make(out, edits())


if __name__ == '__main__':
    assert sys.argv[1] == '--test'
    before, after = make536.payload(make538.edits()), make536.payload(edits())
    changed = sorted(name for name in after if after[name] != before.get(name))
    assert before.keys() == after.keys() and changed == CHANGED, changed
    print(len(after), 'files; differ from 5.38:', *changed, sep='\n  ')
