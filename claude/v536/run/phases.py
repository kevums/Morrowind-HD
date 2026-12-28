"""Milliseconds a frame by part of the frame, for the named waits of a plan: python -B phases.py NAME... [--by STEPWORD]
Only the game's own timing windows that lie wholly inside a step count (openmw-ps3-performance.tsv, about 5 s each)."""
import csv
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2] / 'openmw-ps3'
KEYS = ('mean_frame_us', 'worst_frame_us', 'lua_sync', 'lua_start', 'lua_finish', 'gui', 'physics', 'mechanics', 'world', 'rendering', 'ui_submit_us')


def steps_of(text):
    found = [(int(h) * 3600 + int(m) * 60 + float(s), what.strip()) for h, m, s, what in re.findall(
        r'\[(\d+):(\d+):([\d.]+) \w\][^\n]*\[P536\] STEP \d+ ([^\r\n]*?)(?: at=[^\r\n]*)?\r?\n', text)]
    return [(a, b, what) for (a, what), (b, _) in zip(found, found[1:])]


def read(name):
    run = json.loads((HERE / 'out' / name / 'run.json').read_text())
    folder = ROOT / run['run']
    steps = steps_of((folder / 'TTY.log').read_bytes().replace(b'\0', b'').decode('utf-8', 'replace'))
    parts = {}
    for row in csv.DictReader((folder / 'openmw-ps3-performance.tsv').open(), delimiter='\t'):
        a, b = (int(row[k]) / 1e6 % 86400 for k in ('window_start_us', 'window_end_us'))
        for start, end, what in steps:
            if start <= a and b <= end:
                parts.setdefault(what, []).append(row)
    return run, parts


def main(names):
    for name in names:
        run, parts = read(name)
        print('==', name, run['link'], 'mods', run['mods'], 'mask', run['mask'], run['switches'])
        print('   %-18s %6s ' % ('step', 'frames') + ' '.join('%9s' % k.replace('_us', '').replace('_frame', '')[:9] for k in KEYS))
        for what, rows in parts.items():
            frames = [int(r['frames']) for r in rows]
            mean = {k: (max if k == 'worst_frame_us' else sum)(float(r[k]) * (1 if k == 'worst_frame_us' else n) for r, n in zip(rows, frames))
                    for k in KEYS}
            print('   %-18s %6d ' % (what[:18], sum(frames)) + ' '.join(
                '%9.2f' % (mean[k] / (1 if k == 'worst_frame_us' else sum(frames)) / 1000) for k in KEYS))


if __name__ == '__main__':
    main([a for a in sys.argv[1:] if not a.startswith('-')])
