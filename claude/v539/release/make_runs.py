"""release/runs.json: those of runs-planned.json that have ended well (exit 0 in queue.log and DONE in the log), in that order; says which are missing.

  python -B claude/v539/release/make_runs.py [--write]
"""
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
WORK = HERE.parents[2]
planned = json.loads((HERE / 'runs-planned.json').read_text(encoding='utf-8'))
ended = dict(re.findall(r'^(?:\d+ )?(\S+) (\d+)$', (WORK / 'claude/v536/logs/queue.log').read_text(), re.M))
good, missing = {}, []
for name, text in planned.items():
    place = WORK / 'claude/v536/run/out' / name / 'run.json'
    if not place.exists():
        missing.append(name)
        continue
    log = WORK / 'openmw-ps3' / json.loads(place.read_text(encoding='utf-8'))['run'] / 'TTY.log'
    data = log.read_bytes().replace(b'\0', b'')
    if ended.get(name) == '0' and b'[P536] DONE' in data and b'[P536] FAIL' not in data:
        good[name] = text
    else:
        missing.append(f'{name} (exit {ended.get(name)}, DONE {b"[P536] DONE" in data}, FAIL {b"[P536] FAIL" in data})')
print(len(good), 'good:', ' '.join(good))
print(len(missing), 'not there or not good:', ' '.join(missing))
if '--write' in sys.argv:
    (HERE / 'runs.json').write_text(json.dumps(good, indent=1, ensure_ascii=False) + '\n', encoding='utf-8', newline='\n')
