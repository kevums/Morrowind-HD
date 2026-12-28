"""Frame time on foot at one and the same dock (Sadrith Mora) right after arrival, in every run whose plan begins there: tells a slower program from a busy PC.

  python -B claude/v536/run/dockrate.py [SINCE as MM-DD HH:MM]
"""
import csv
from datetime import datetime
import json
from pathlib import Path
import re
import statistics
import sys

import plans

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2] / 'openmw-ps3'
since = datetime.strptime('2026-' + (sys.argv[1] if len(sys.argv) > 1 else '12-22 12:00'), '%Y-%m-%d %H:%M').timestamp()
rows = []
for place in (HERE / 'out').iterdir():
    file = place / 'run.json'
    if not file.is_file() or file.stat().st_mtime < since:
        continue
    run = json.loads(file.read_text(encoding='utf-8'))
    if not run.get('run') or run.get('plan') not in plans.PLANS:
        continue
    try:
        first = next(s for s in plans.PLANS[run['plan']]()['steps'] if s['op'] in ('goto', 'crowd', 'safe'))
    except (StopIteration, TypeError, KeyError):
        continue
    if first['op'] != 'goto' or abs(first.get('x', 0) - plans.DOCK['x']) > 300 or abs(first.get('y', 0) - plans.DOCK['y']) > 300:
        continue
    folder = ROOT / run['run']
    log, table = folder / 'TTY.log', folder / 'openmw-ps3-performance.tsv'
    if not (log.is_file() and table.is_file()) or log.stat().st_size > 60_000_000:
        continue
    text = log.read_bytes().replace(b'\0', b'').decode('utf-8', 'replace')
    steps = [(int(h) * 3600 + int(m) * 60 + float(s), what) for h, m, s, what in re.findall(r'\[(\d+):(\d+):([\d.]+) \w\][^\n]*\[P536\] STEP \d+ (\S+)', text)]
    came = next((i for i, (_, what) in enumerate(steps) if what == 'goto'), None)
    if came is None or came + 2 >= len(steps):
        continue
    start = steps[came + 1][0]
    end = next((t for t, what in steps[came + 1:] if what not in ('wait', 'clear', 'report', 'mark')), start + 15)
    got = [float(r['mean_frame_us']) / 1000 for r in csv.DictReader(table.open(), delimiter='\t')
           if start - 0.1 <= int(r['window_start_us']) / 1e6 % 86400 and int(r['window_end_us']) / 1e6 % 86400 <= min(end, start + 15.5) + 0.1]
    if got:
        started = next(folder.rglob('stdout.txt'), log).stat().st_ctime
        rows.append((started, place.name, run['link'], run.get('mods'), run.get('mask'), run.get('display'), bool(run.get('released')), len(got), statistics.median(got)))
for started, name, link, mods, mask, display, released, n, ms in sorted(rows):
    print(f'{datetime.fromtimestamp(started):%d.%m %H:%M} {name:14s} {link:10s} mods {mods} mask {mask} {display:8s} {"released" if released else "older":8s} windows {n:2d}  {ms:6.1f} ms')
