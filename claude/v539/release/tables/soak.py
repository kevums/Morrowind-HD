"""Stuck places in the two-hour soak of 5.38, at each report: the last census line before it."""
import json
import re
from pathlib import Path
WORK = Path(__file__).resolve().parents[4]
run = json.loads((WORK / 'claude/v536/run/out/soak-long/run.json').read_text(encoding='utf-8'))
text = (WORK / 'openmw-ps3' / run['run'] / 'TTY.log').read_bytes().replace(b'\0', b'').replace(b'\r', b'').decode('utf-8', 'replace')
clock, start, last = 0.0, None, {}
print('mark     minute  loaded        refs   parked  custom      state   young       near')
for line in text.split('\n'):
    m = re.match(r'\[(\d+):(\d+):([\d.]+) \w\]', line)
    if m:
        clock = int(m[1]) * 3600 + int(m[2]) * 60 + float(m[3])
    if 'OPENMW_PS3_CELL_RESIDENT' in line:
        last = dict(re.findall(r'(\w+)=(\S+)', line))
    m = re.search(r'\[P536\] FRAMES label=(dock\d+|end) ', line)
    if m and last:
        start = clock if start is None else start
        print('%-7s %7.1f %7s %11s %8s %7s %10s %7s %10s' % (m[1], (clock - start) / 60, last['loaded'], last['refs'], last['parked'],
              last.get('lua_custom', '0/0'), last.get('lua_state', '0/0'), last.get('young', '-'), last.get('near', '-')))
