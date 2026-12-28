"""End a run of mine that waits in the queue with outdated files, as soon as its own emulator writes its log:
python -B claude/v536/run/stop_at_start.py NAME        (go.py then puts everything back and the queue goes on)"""
from pathlib import Path
import os
import subprocess
import sys
import time

WORK = Path(__file__).resolve().parents[3]
EMU = WORK / 'openmw-ps3/reports/runtime/wp1711-v391-simulated-move-6411/portable'
name, begun = sys.argv[1], time.time()
until = begun + 5 * 3600
while time.time() < until:
    time.sleep(3)
    lock = WORK / 'claude/rpcs3.lock'
    try:
        held = lock.read_text(encoding='utf-8')
        fresh = (EMU / 'log/TTY.log').stat().st_mtime > begun
    except OSError:
        continue
    if not held.strip().endswith(' ' + name):
        if fresh:
            sys.exit(f'{name} is not the running one any more: {held.strip()}')
        continue
    if not fresh:
        continue
    time.sleep(12)
    asked = subprocess.run(['powershell', '-NoProfile', '-Command', 'Get-Process rpcs3 -ErrorAction SilentlyContinue | ForEach-Object { "$($_.Id)|$($_.Path)" }'],
                           capture_output=True, text=True).stdout.split('\n')
    mine = [int(line.split('|')[0]) for line in asked if '|' in line and Path(line.split('|')[1].strip()) == EMU / 'rpcs3.exe']
    if len(mine) == 1 and lock.read_text(encoding='utf-8').strip().endswith(' ' + name):
        subprocess.run(['powershell', '-NoProfile', '-Command', f'Stop-Process -Id {mine[0]}'], check=True)
        print(time.strftime('%H:%M:%S'), 'ended my emulator', mine[0], 'of', name)
        break
