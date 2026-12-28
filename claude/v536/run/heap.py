"""Memory along a run, from the heartbeat lines between the plan's steps: python -B heap.py NAME... [--every]
kernel = free main memory outside the heap, arena = heap taken from it, used = in use inside the heap (MiB)."""
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2] / 'openmw-ps3'


def clock(h, m, s):
    return int(h) * 3600 + int(m) * 60 + float(s)


def session(name, folder):
    full = HERE / 'out' / name / 'session-full.log'   # a long run (soak.py): the game keeps only the newest part
    return full if full.is_file() else folder / 'openmw-ps3-session.log'


def read(name):
    run = json.loads((HERE / 'out' / name / 'run.json').read_text())
    folder = ROOT / run['run']
    text = (folder / 'TTY.log').read_bytes().replace(b'\0', b'').decode('utf-8', 'replace')
    steps = [(clock(*m[:3]), m[3] + ' ' + m[4]) for m in
             re.findall(r'\[(\d+):(\d+):([\d.]+) \w\][^\n]*\[P536\] STEP (\d+) ([^\r\n]*?)(?: at=[^\r\n]*)?\r?\n', text)]
    rows = []
    for m in re.finditer(r'us=(\d+) event=heartbeat .*?kernel=(\d+) arena=(\d+) used=(\d+) free=(\d+)',
                         session(name, folder).read_bytes().replace(b'\0', b'').decode('utf-8', 'replace')):
        at = int(m[1]) / 1e6 % 86400
        step = next((s for t, s in reversed(steps) if t <= at), 'load')
        rows.append((step, *(int(x) / 1048576 for x in m.groups()[1:])))
    return run, rows


if __name__ == '__main__':
    for name in [a for a in sys.argv[1:] if a != '--every']:
        run, rows = read(name)
        play = [r for r in rows if r[0] != 'load']
        print('==', name, run['link'], 'mods', run['mods'], 'mask', run['mask'], len(rows), 'heartbeats')
        if '--every' in sys.argv:
            for r in rows:
                print('   %-34s kernel %6.2f arena %7.2f used %7.2f free %6.2f' % r)
        for i, label in ((1, 'kernel'), (2, 'arena'), (3, 'used')):
            v = [r[i] for r in play]
            if v:
                print('   %-6s first %7.2f least %7.2f most %7.2f last %7.2f' % (label, v[0], min(v), max(v), v[-1]))
