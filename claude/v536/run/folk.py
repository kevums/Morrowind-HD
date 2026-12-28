"""Two runs of the plan nightfolk side by side: who is there, who carries the script, who is away from the own place, and NPC Schedule's log.

    python -B claude/v536/run/folk.py folk-on folk-off
"""
import json
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import go

ROW = re.compile(r'\[P536\] FOLK (\S+) people=(\d+) there=(\d+) script=(\d+) away=(\d+)(?: hit=(\d+))? ?([^\n]*)')
CENSUS = re.compile(r'\[(\d+:\d+):[\d.]+ \w\][^\n]*OPENMW_PS3_CELL_RESIDENT [^\n]*?loaded=(\d+) refs=(\d+)[^\n]*?parked=(\d+)([^\n]*)')


def load(name):
    run = json.loads((go.OUT / name / 'run.json').read_text(encoding='utf-8'))['run']
    for place in (Path(go.solo.ROOT) / run / 'TTY.log', go.OUT / name / 'TTY.log'):
        if place.is_file():
            return place.read_bytes().replace(b'\0', b'').replace(b'\r', b'').decode('utf-8', 'replace')
    raise FileNotFoundError(run)


def person(word):
    m = re.fullmatch(r'(.+?)(-?)(\*?)(?:@(\d+))?', word)
    return m[1], (m[2] == '', m[3] == '*', int(m[4] or 0))


def table(text):
    found = {}
    for label, *numbers, rest in ROW.findall(text):
        found[label] = ([int(n or 0) for n in numbers], [person(w) for w in rest.split()])
    return found


names = sys.argv[1:]
texts = {n: load(n) for n in names}
tables = {n: table(t) for n, t in texts.items()}
print('%-18s' % 'place', *('%-34s' % n for n in names))
for label in tables[names[0]]:
    print('%-18s' % label, *('people %3d there %3d script %3d away %3d hit %3d  ' % tuple(tables[n][label][0]) if label in tables[n] else '-' for n in names))
if len(names) == 2:
    for label in tables[names[0]]:
        if not all(label in tables[n] for n in names):
            continue
        a, b = (Counter((who, there) for who, (there, _, _) in tables[n][label][1]) for n in names)
        gone = sorted(f'{who}{"" if there else " (hidden)"}' for who, there in (a - b).elements()), sorted(f'{who}{"" if there else " (hidden)"}' for who, there in (b - a).elements())
        if any(gone):
            print('  %s only in %s: %s | only in %s: %s' % (label, names[0], ', '.join(gone[0]) or 'nobody', names[1], ', '.join(gone[1]) or 'nobody'))
for n in names:
    print(n, 'places in memory:')
    for minute, loaded, refs, parked, rest in CENSUS.findall(texts[n])[-60:]:
        kinds = ' '.join(re.findall(r' ((?:player|near|script|young|queued|state|moved|live|door|lua_state|lua_custom|helpers)=\d+/\d+| held=\w+:\d+)', rest))
        print('   %s loaded %3s refs %6s parked %3s  %s' % (minute, loaded, refs, parked, kinds))
