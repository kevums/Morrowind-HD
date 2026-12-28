"""Writes down when another project's emulator starts and ends on this PC, and ours, so that both sides can tell which of their runs overlapped.

  python -B claude/v536/run/watch_others.py      until queue.log says that the list has ended, at most ten hours; log: claude/v536/logs/other-emulator.log
"""
from datetime import datetime
from pathlib import Path
import time

import mine

LOGS = Path(__file__).resolve().parents[1] / 'logs'
ends = (LOGS / 'queue.log').read_text().count('queue ended')
known, until = {}, time.time() + 36000
with (LOGS / 'other-emulator.log').open('a', encoding='utf-8') as out:
    while time.time() < until and (LOGS / 'queue.log').read_text().count('queue ended') == ends:
        now = mine.emulators()
        for pid, path in now.items():
            if pid not in known:
                print(f'{datetime.now():%Y-%m-%d %H:%M:%S} running {"ours" if path and path.is_relative_to(mine.WORK) else "other"} {pid} {path}', file=out, flush=True)
        for pid in known.keys() - now.keys():
            print(f'{datetime.now():%Y-%m-%d %H:%M:%S} ended   {pid}', file=out, flush=True)
        known = now
        time.sleep(3)
