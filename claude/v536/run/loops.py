"""Memory of a run round by round: at every report mark the nearest heartbeat, and the least free memory since the last mark.

  python -B claude/v536/run/loops.py NAME...
"""
import json
from pathlib import Path
import re
import sys

import heap


def slope(values):
    """MiB per round over the second half, by least squares."""
    n = len(values)
    if n < 3:
        return 0.0
    mx, my = (n - 1) / 2, sum(values) / n
    return sum((i - mx) * (v - my) for i, v in enumerate(values)) / sum((i - mx) ** 2 for i in range(n))


for name in sys.argv[1:]:
    run = json.loads((heap.HERE / 'out' / name / 'run.json').read_text())
    folder = heap.ROOT / run['run']
    text = (folder / 'TTY.log').read_bytes().replace(b'\0', b'').decode('utf-8', 'replace')
    session = heap.session(name, folder).read_bytes().replace(b'\0', b'').decode('utf-8', 'replace')
    marks = [(heap.clock(*m[:3]), m[3], int(m[4]) / 1024) for m in re.findall(
        r'\[(\d+):(\d+):([\d.]+) \w\][^\n]*\[P536\] FRAMES label=(\w+) [^\n]*?lua_kib=(\d+)', text)]
    beats = [(int(m[1]) / 1e6 % 86400, *(int(x) / 1048576 for x in m.groups()[1:])) for m in re.finditer(
        r'us=(\d+) event=heartbeat .*?kernel=(\d+) arena=(\d+) used=(\d+) free=(\d+)', session)]
    print('==', name, run['link'], 'mask', run['mask'], len(marks), 'marks', len(beats), 'heartbeats')
    if not marks or not beats:
        continue
    print('   %-10s %7s %8s %7s %7s %7s %8s' % ('mark', 'script', 'kernel', 'least', 'arena', 'used', 'time'))
    last, rows = 0, []
    for at, label, lua in marks:
        near = min(beats, key=lambda b: abs(b[0] - at))
        between = [b[1] for b in beats if last < b[0] <= at] or [near[1]]
        rows.append((lua, near[1], min(between), near[2], near[3]))
        print('   %-10s %7.2f %8.2f %7.2f %7.2f %7.2f %8.0f' % (label, *rows[-1], at - marks[0][0]))
        last = at
    rounds = [r for r, m in zip(rows, marks) if re.search(r'\d$', m[1])]
    half = rounds[len(rounds) // 2:]
    print('   trend over the second half, MiB a mark: script %+.3f kernel %+.3f used %+.3f' % tuple(
        slope([r[i] for r in half]) for i in (0, 1, 4)))
