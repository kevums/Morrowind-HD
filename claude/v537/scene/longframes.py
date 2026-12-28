"""Frames over 100 ms of `vivec` runs, per arrival and in the flight, and what they were spent on.
python -B claude/v537/scene/longframes.py RUN [RUN ...]"""
import re
import sys
from pathlib import Path

OUT = Path(__file__).resolve().parents[2] / 'v536/run/out'
for name in sys.argv[1:]:
    text = (OUT / name / 'session.log').read_bytes().decode('latin1').replace('\0', '')
    t0 = int(re.search(r' us=(\d+) ', text)[1]) / 1e6
    rows = []
    for line in (OUT / name / 'openmw-claude-slowframes.txt').read_text(encoding='latin1').splitlines():
        pairs = dict(re.findall(r'(\w+)=([\d.]+)', line))
        if 'total_ms' in pairs:
            parts = sorted(((int(float(v)), k) for k, v in pairs.items() if k not in ('total_ms', 'heap_used_mb', 'heap_free_mb', 'blocks', 'at_s')), reverse=True)
            rows.append((int(pairs['at_s']), int(pairs['total_ms']), parts))
    ready = [int(us) / 1e6 for us in re.findall(r' us=(\d+) event=exterior phase=\S+ detail=exterior_ready', text)]
    print(f'== {name}: {len(rows)} long frames logged, log starts {t0:.0f}, arrivals {[round(r - t0) for r in ready]}')
    print('   sum of the scene sweep in all of them:', sum(v for _, _, p in rows for v, k in p if k.startswith('world_scene_sweep')), 'ms')
    for at, total, parts in rows:
        if total >= 400:
            print(f'   {at:4d} s {total:6d} ms ', ' '.join(f'{k}={v}' for v, k in parts[:5]))
    last = max(at for at, _, parts in rows if dict((k, v) for v, k in parts).get('world_scene_sweep', 0) >= 1000)   # the last arrival
    flight = [(total, parts) for at, total, parts in rows if at > last + 6]
    print(f'   flight: {len(flight)} long frames, longest {sorted((t for t, _ in flight), reverse=True)[:10]}, longest sweep in one frame',
          sorted((v for _, p in flight for v, k in p if k == 'world_scene_sweep'), reverse=True)[:8])
