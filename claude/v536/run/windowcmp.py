"""Frame times of the window test side by side: python -B windowcmp.py NAME... (mean / 95 % / longest in ms, script heap in MiB)."""
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2] / 'openmw-ps3'


def frames(name):
    run = json.loads((HERE / 'out' / name / 'run.json').read_text())
    text = (ROOT / run['run'] / 'TTY.log').read_bytes().decode('utf-8', 'replace')
    out = {}
    for m in re.finditer(r'\[P536\] FRAMES label=(\S+) fps=([\d.]+) over50=(\d+) lua_kib=(\d+) n=(\d+) mean=([\d.]+) p50=[\d.]+ p95=([\d.]+) max=([\d.]+)', text):
        out[m[1]] = tuple(float(m[k]) for k in (2, 3, 4, 5, 6, 7, 8))
    return out


runs = [frames(n) for n in sys.argv[1:]]
print('%-9s' % 'step' + ''.join('%26s' % n for n in sys.argv[1:]))
for label in runs[0]:
    print('%-9s' % label + ''.join('%26s' % ('%.0f / %.0f / %.0f (%.1f)' % (r[label][4], r[label][5], r[label][6], r[label][2] / 1024) if label in r else '-') for r in runs))
