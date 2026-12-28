"""The written-down states of two runs of one plan side by side (what lies in the pack, what is open, what was pressed): prints what differs.

  python -B claude/v536/run/samestates.py OLD NEW
"""
import difflib
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
TIMING = re.compile(r' (?:at|sim|lua_kib|fps|over50|n|mean|p\d\d|max)=\S+')


def states(name):
    run = json.loads((HERE / 'out' / name / 'run.json').read_text(encoding='utf-8'))
    text = (HERE.parents[2] / 'openmw-ps3' / run['run'] / 'TTY.log').read_bytes().replace(b'\0', b'').replace(b'\r', b'').decode('utf-8', 'replace')
    found = re.findall(r'\[P536\] ([^\n]*)', text)
    return [TIMING.sub('', s).rstrip() for s in found if not s.startswith(('FRAMES', 'READY', 'PROBL', 'START'))]


a, b = map(states, sys.argv[1:3])
same = sum(x == y for x, y in zip(a, b))
print(f'{sys.argv[1]}: {len(a)} lines, {sys.argv[2]}: {len(b)} lines, {same} equal in their place')
for line in difflib.unified_diff(a, b, *sys.argv[1:3], n=0, lineterm=''):
    print(line[:260])
