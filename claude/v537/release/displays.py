"""One line a run for the table of the display settings: python -B claude/v537/release/displays.py RUN...
steps, problems, pictures, free system memory (first, least, last), copied draws of the left eye compared / different."""
import json, re, subprocess, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]; OUT = ROOT / 'claude/v536/run/out'
for name in sys.argv[1:]:
    run = json.loads((OUT / name / 'run.json').read_text(encoding='utf-8')); folder = ROOT / 'openmw-ps3' / run['run']
    tty = (folder / 'TTY.log').read_bytes().replace(b'\0', b'').decode('latin1')
    log = (folder / 'openmw-ps3-session.log').read_bytes().replace(b'\0', b'').decode('latin1')
    spu = OUT / name / 'openmw-claude-spu.txt'; spu = spu.read_bytes().replace(b'\0', b'').decode('latin1') if spu.is_file() else ''
    done = re.findall(r'\[P536\] (DONE[^\r\n]*|FAIL[^\r\n]*)', tty)
    free = [int(k) / 2**20 for k in re.findall(r'event=heartbeat .*?kernel=(\d+)', log)][1:]
    left = [(int(a), int(b)) for a, b in re.findall(r'LEFT_COPY .*?checked_total=(\d+) mismatched_total=(\d+)', spu)]
    pics = len(re.findall(r'\[P536\] SHOT ', tty))
    print('%-14s %-9s %-10s %-14s pictures %2d  free %5.2f %5.2f %5.2f  left eye compared %s different %s' % (
        name, run.get('display'), run['link'], done[-1][:14] if done else 'no end', pics, *( (free[0], min(free), free[-1]) if free else (0, 0, 0)),
        max((a for a, b in left), default='-'), max((b for a, b in left), default='-')))
