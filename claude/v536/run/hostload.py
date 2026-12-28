"""How busy this PC is while a test runs: a frame rate from the emulator is worth something only on a quiet PC.

  python -B claude/v536/run/hostload.py             until queue.log says that the list has ended, at most ten hours; log: claude/v536/logs/hostload.tsv
  python -B claude/v536/run/hostload.py NAME...     mean load while these finished runs were on

Columns: time, all threads busy (%), our emulator, other emulators, everything else (in threads), the three busiest others.
"""
import ctypes
from datetime import datetime
import json
import os
from pathlib import Path
import subprocess
import sys
import time

import mine

LOGS = Path(__file__).resolve().parents[1] / 'logs'
LOG = LOGS / 'hostload.tsv'
QUERY = "Get-CimInstance Win32_PerfRawData_PerfProc_Process | ForEach-Object { '{0}|{1}|{2}|{3}' -f $_.IDProcess, $_.Name, $_.PercentProcessorTime, $_.Timestamp_Sys100NS }"


def sample():
    text = subprocess.run(['pwsh', '-NoProfile', '-Command', QUERY], capture_output=True, text=True).stdout
    rows = [line.split('|') for line in text.splitlines() if line.count('|') == 3]
    return {int(p): (name.split('#')[0], int(used), int(at)) for p, name, used, at in rows if name not in ('Idle', '_Total')}


def record():
    ends = (LOGS / 'queue.log').read_text().count('queue ended')
    until, old = time.time() + 36000, sample()
    while time.time() < until and (LOGS / 'queue.log').read_text().count('queue ended') == ends:
        time.sleep(12)
        new, ours, other, rest = sample(), 0.0, 0.0, []
        emulators = mine.emulators()
        for pid, (name, used, at) in new.items():
            if pid in old and old[pid][0] == name and at > old[pid][2]:
                threads = (used - old[pid][1]) / (at - old[pid][2])
                if pid in emulators:
                    path = emulators[pid]
                    if path and path.is_relative_to(mine.WORK):
                        ours += threads
                    else:
                        other += threads
                elif threads > 0.02:
                    rest.append((threads, name))
        rest.sort(reverse=True)
        total = ours + other + sum(t for t, _ in rest)
        with LOG.open('a', encoding='utf-8', newline='\n') as out:
            print(f'{datetime.now():%Y-%m-%d %H:%M:%S}', f'{100 * total / os.cpu_count():.0f}', f'{ours:.2f}', f'{other:.2f}', f'{sum(t for t, _ in rest):.2f}',
                  ' '.join(f'{n}={t:.2f}' for t, n in rest[:3]), sep='\t', file=out)
        old = new


def show(names):
    rows = [line.split('\t') for line in LOG.read_text(encoding='utf-8').splitlines()]
    for name in names:
        path = mine.WORK / 'claude/v536/run/out' / name / 'run.json'
        run = json.loads(path.read_text(encoding='utf-8'))
        end = path.stat().st_mtime
        start = next((mine.WORK / 'openmw-ps3' / run['run']).rglob('stdout.txt')).stat().st_ctime     # 'seconds' in run.json includes the wait
        got = [r for r in rows if start + 20 <= datetime.strptime(r[0], '%Y-%m-%d %H:%M:%S').timestamp() <= end - 10]
        if got:
            mean = [sum(float(r[i]) for r in got) / len(got) for i in range(1, 5)]
            print(f'{name}: {len(got)} samples, PC busy {mean[0]:.0f} %, in threads: ours {mean[1]:.2f}, other emulator {mean[2]:.2f}, everything else {mean[3]:.2f}')
        else:
            print(name, 'no samples')


if __name__ == '__main__':
    show(sys.argv[1:]) if sys.argv[1:] else record()
