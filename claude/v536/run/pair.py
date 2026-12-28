"""Memory and the areas in memory at every report of one or two runs: the last heartbeat and the last census before it.

    python -B claude/v536/run/pair.py stuck-on stuck-off
"""
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import heap

MB = 1048576


def load(name):
    run = json.loads((HERE / 'out' / name / 'run.json').read_text(encoding='utf-8'))
    folder = heap.ROOT / run['run']
    text = (folder / 'TTY.log').read_bytes().replace(b'\0', b'').replace(b'\r', b'').decode('utf-8', 'replace')
    beats = [(int(m[1]) / 1e6 % 86400, [int(x) / MB for x in m.groups()[1:]]) for m in
             re.finditer(r'us=(\d+) event=heartbeat .*?kernel=(\d+) arena=(\d+) used=(\d+)',
                         heap.session(name, folder).read_bytes().replace(b'\0', b'').decode('utf-8', 'replace'))]
    marks, census, now = [], [], 0.0
    for line in text.split('\n'):
        m = re.match(r'\[(\d+):(\d+):([\d.]+) \w\]', line)
        if m:
            now = heap.clock(*m.groups())
        if 'OPENMW_PS3_CELL_RESIDENT' in line:
            census.append((now, line))
        m = re.search(r'\[P536\] STEP \d+ report (\S+)', line) or re.search(r'\[P536\] FOLK (\S+) ', line)
        if m:
            marks.append((now, m[1], len(census)))
    return beats, census, marks


def fields(line):
    keep = re.findall(r' ((?:loaded|refs|parked|lua_custom|lua_state|moved|young|helpers)=[\d/]+|held=\w+:\d+)', line)
    return ' '.join(keep)


def main(names):
    data = {n: load(n) for n in names}
    for index, (_, label, _) in enumerate(data[names[0]][2]):
        for n in names:
            beats, census, marks = data[n]
            if index >= len(marks):
                print('%-20s %-10s -' % (label, n)); continue
            at, own, seen = marks[index]
            before = [b for b in beats if b[0] <= at]
            row = before[-1][1] if before else [float('nan')] * 3
            print('%-20s %-10s kernel %6.2f arena %6.2f used %6.2f  %s' % (own, n, *row, fields(census[seen - 1][1]) if seen else ''))
    for n in names:
        beats, census, marks = data[n]
        play = [b[1][0] for b in beats if marks and b[0] >= marks[0][0]]
        if play:
            print('%-10s least kernel free from the first report on %.2f, below 9 MiB in %d of %d heartbeats' % (n, min(play), sum(k < 9 for k in play), len(play)))


main(sys.argv[1:])
