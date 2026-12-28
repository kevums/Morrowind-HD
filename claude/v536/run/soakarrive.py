"""Every arrival of a running or finished soak: how it was prepared, and the 'no skeleton' lines of its first frames."""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import aim
import go


def text_of(name):
    done = go.OUT / name / 'run.json'
    if done.is_file():
        run = json.loads(done.read_text(encoding='utf-8'))
        return (go.solo.ROOT / run['run'] / 'TTY.log').read_bytes() if hasattr(go.solo, 'ROOT') else (Path('openmw-ps3') / run['run'] / 'TTY.log').read_bytes()
    with aim.shared(go.solo.HDD.parent / 'log/TTY.log') as f:
        return f.read()


def main(name):
    text = text_of(name).replace(b'\0', b'').decode('utf-8', 'replace')
    parts = re.split(r'\[P536\] STEP (\d+) (\w+)', text)
    rows = []
    for n in range(1, len(parts) - 2, 3):
        step, op, body = int(parts[n]), parts[n + 1], parts[n + 2]
        if op != 'crowd':
            continue
        place = re.search(r'\[P536\] CROWD (.+?) people=(\d+) here=(\d+)', body) or re.search(r'\[P536\] CROWD (.+?) people=(\d+) here=(\d+)', parts[n - 1][-3000:])
        prep = re.search(r'EXTERIOR_PREPARED passes=(\d+) residents=(\d+) registered=(\d+) ms=(\d+) live=(\d+) ready=(\d+) near_ready=(\d+)', body)
        cells = len(re.findall(r'I\] Loading cell', body)), len(re.findall(r'CELL_RESTORE', body)), len(re.findall(r'I\] Unloading cell', body))
        skel = body.count('no skeleton')
        begin = re.search(r'\[(\d+):(\d+):([\d.]+) \w\]', body)
        rows.append((step, (place[1] if place else '?')[:34], place[2] if place else '?', place[3] if place else '?', prep.groups()[:4] if prep else '-', cells, skel, begin[0][1:9] if begin else ''))
    for r in rows:
        print('%5d %-34s people %3s here %3s prepared %-28s loaded/restored/unloaded %-12s skeleton %d  %s' % (r[0], r[1], r[2], r[3], r[4], r[5], r[6], r[7]))


main(sys.argv[1])
