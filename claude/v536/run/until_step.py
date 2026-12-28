"""Ends as soon as a run has reached a step:  python -B claude/v536/run/until_step.py RUN STEP_NAME   (exit 1: the run is over)
STEP_NAME "start": as soon as the emulator of that run writes its log."""
from pathlib import Path
import re
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import aim

run, name = sys.argv[1:]
LOCK = HERE.parents[1] / 'rpcs3.lock'
TTY = HERE.parents[2] / 'openmw-ps3/reports/runtime/wp1711-v391-simulated-move-6411/portable/log/TTY.log'
begun = 0
while True:
    held = LOCK.is_file() and LOCK.read_text().endswith('go.py ' + run)
    if held:
        begun = begun or time.time()
        if TTY.is_file() and TTY.stat().st_mtime > begun + 1:
            with aim.shared(TTY) as f:
                text = f.read().decode('utf-8', 'replace').replace('\0', '')
            found = [text[:60]] if name == 'start' else re.findall(r'STEP \d+ \w+ ' + re.escape(name) + r' at=.*', text)
            if found:
                print(time.strftime('%H:%M:%S'), found[-1])
                sys.exit(0)
    elif begun:
        print(time.strftime('%H:%M:%S'), 'the run is over')
        sys.exit(1)
    time.sleep(2)
