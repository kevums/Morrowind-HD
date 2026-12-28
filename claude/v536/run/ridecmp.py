"""One line per phase and ride: python -B claude/v536/run/ridecmp.py NAME...  (frames per second; motion ms mean / 95 % / longest)"""
import json, re, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]
table = {}
for name in sys.argv[1:]:
    run = json.loads((ROOT / 'claude/v536/run/out' / name / 'run.json').read_text())
    folder = next((v for v in run.values() if isinstance(v, str) and 'reports' in v), None)
    text = (ROOT / 'openmw-ps3' / folder / 'TTY.log').read_text(errors='replace')
    for kind, label, rest in re.findall(r'(FRAMES|MOTION|SEGMENTS) label=(\S+) (.*)', text):
        table.setdefault(label.replace('player.', ''), {}).setdefault(name, {})[kind] = dict(re.findall(r'(\w+)=([\d.]+)', rest))
print('%-10s' % 'phase' + ''.join('%-31s' % n for n in sys.argv[1:]))
for label, runs in table.items():
    line = '%-10s' % label
    for name in sys.argv[1:]:
        f, m = runs.get(name, {}).get('FRAMES', {}), runs.get(name, {}).get('MOTION', {})
        line += '%-31s' % ('%5s fps' % f.get('fps', '-') + ('  %6s %6s %7s' % (m['mean'], m['p95'], m['max']) if m else ''))
    print(line)
