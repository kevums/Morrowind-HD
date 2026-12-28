"""Standing in Balmora with the mods off and on: python -B still.py NAME... Second half of each run; memory in MiB, times in ms a frame."""
import csv
import json
import sys
from pathlib import Path

import heap

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2] / 'openmw-ps3'
KEYS = ('lua_sync', 'lua_start', 'lua_finish', 'gui', 'world', 'mechanics', 'rendering')

print('%-14s %8s %8s %8s %8s | %7s ' % ('run', 'kernel', 'least', 'arena', 'used', 'frame') + ' '.join('%10s' % k for k in KEYS))
for name in sys.argv[1:]:
    beats = heap.read(name)[1]
    beats = beats[len(beats) // 2:]
    mean = lambda k: sum(b[k] for b in beats) / len(beats)
    run = json.loads((HERE / 'out' / name / 'run.json').read_text())['run']
    with (ROOT / run / 'openmw-ps3-performance.tsv').open(errors='replace') as f:
        rows = [r for r in csv.DictReader(f, delimiter='\t') if r['frames'] and int(r['frames']) > 40]
    rows = rows[len(rows) // 2:]
    n = sum(int(r['frames']) for r in rows)
    each = lambda k: sum(float(r[k]) * int(r['frames']) for r in rows) / n / 1e3
    print('%-14s %8.2f %8.2f %8.2f %8.2f | %7.1f ' % (name, mean(1), min(b[1] for b in beats), mean(2), mean(3), each('mean_frame_us'))
          + ' '.join('%10.2f' % each(k) for k in KEYS))
