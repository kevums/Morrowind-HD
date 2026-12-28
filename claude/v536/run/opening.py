"""Opening and change of category of the window test from its raw frame lists: python -B opening.py NAME...
Opening: the frames of 50 ms and more at the start, added up. A change of category: all frames of 50 ms and more in
both rounds, added up, over the number of changes that a round has room for (every sixth frame)."""
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2] / 'openmw-ps3'
for name in sys.argv[1:]:
    run = json.loads((HERE / 'out' / name / 'run.json').read_text())
    text = (ROOT / run['run'] / 'TTY.log').read_bytes().decode('utf-8', 'replace')
    raw = {m[1]: [int(x) for x in m[2].split()] for m in re.finditer(r'RAW label=(\S+) ([\d ]+)', text)}
    start = []
    for k in ('open1', 'open2'):
        total = 0
        for x in raw[k]:
            if x < 50:
                break
            total += x
        start.append(total)
    cats = raw['cats1'] + raw['cats2']
    slow = [x for x in cats if x >= 50]
    groups, last = 0, False
    for x in cats:
        groups += x >= 50 and not last
        last = x >= 50
    print('%-12s opening %s  slow frames %d in %d groups, together %d ms: /22 = %.0f, /24 = %.0f, /groups = %.0f, longest %d' % (
        name, start, len(slow), groups, sum(slow), sum(slow) / 22, sum(slow) / 24, sum(slow) / groups, max(cats)))
