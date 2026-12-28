"""The final tests of 5.40 beside the same tests of 5.39, one line for each (only reads finished runs):

  python -B claude/v540/release/final540.py            table, then what went wrong anywhere
"""
import json
from pathlib import Path
import re
import sys
from concurrent.futures import ProcessPoolExecutor

HERE = Path(__file__).resolve().parent
WORK = HERE.parents[2]
sys.path.insert(0, str(WORK / 'claude/v536/run'))
import rides

OUT = WORK / 'claude/v536/run/out'
PAIRS = [('chests540', None), ('oldchests540', None), ('boatpage540b', None), ('boatpagehand540b', None), ('chestskept540', None), ('folk540', 'folk-on'),
         ('dawn540', 'dawn539'), ('lantern540', None), ('lantern540b', None), ('lanternkept', None), ('boarding540', 'boarding539'),
         ('loads540b', 'loads539'), ('hand540', 'hand539'), ('vivec540', None), ('twin540b', 'twin539')]


def look(name):
    place = OUT / name / 'run.json'
    if not place.exists():
        return name, None
    run = json.loads(place.read_text(encoding='utf-8'))
    folder = WORK / 'openmw-ps3' / run['run']
    if not (folder / 'TTY.log').exists():
        return name, None
    tty, session = ((folder / f).read_bytes().replace(b'\0', b'').replace(b'\r', b'').decode('utf-8', 'replace') if (folder / f).exists() else ''
                    for f in ('TTY.log', 'openmw-ps3-session.log'))
    spu = OUT / name / 'openmw-claude-spu.txt'
    spu = spu.read_bytes().replace(b'\0', b'').decode('latin1') if spu.is_file() else ''
    left = [(int(a), int(b)) for a, b in re.findall(r'LEFT_COPY .*?checked_total=(\d+) mismatched_total=(\d+)', spu)] or [(0, 0)]
    free = [int(k) / 2**20 for k in re.findall(r'event=heartbeat .*?kernel=(\d+)', session)][1:] or [0]
    done = re.search(r'\[P536\] DONE steps=(\d+)', tty)
    crash = 0
    with (folder / 'RPCS3.log').open('rb') as f:
        for line in f:
            crash += b'Access violation' in line
    return name, dict(done=int(done[1]) if done else None, fail='[P536] FAIL' in tty, crash=crash, script=tty.count('Execution of script'),
                      shots=len(re.findall(r'\[P536\] SHOT ', tty)), compared=max(a for a, _ in left), different=max(b for _, b in left), free=min(free),
                      dropped=max(tty.count('CELL_PARK_SCRIPT'), session.count('CELL_PARK_SCRIPT')), seconds=run.get('seconds'), link=run.get('link'), mods=run.get('mods'),
                      faults=[l[:200] for l in tty.split('\n') if rides.BAD.search(l) and 'glDisablei' not in l and 'no skeleton' not in l])


if __name__ == '__main__':
    names = [n for pair in PAIRS for n in pair if n]
    with ProcessPoolExecutor(6) as pool:
        seen = dict(pool.map(look, dict.fromkeys(names)))
    print(f"{'run':18}{'steps':>6}{'crash':>6}{'script':>7}{'shots':>6}{'compared':>9}{'diff':>5}{'free MiB':>9}{'stopped':>8}{'s':>6}  link")
    for new, old in PAIRS:
        for name in (new, old):
            if not name:
                continue
            r = seen[name]
            mark = '  ' if name == new else ' ~'
            if not r:
                print(f'{mark}{name:16} not there')
                continue
            print(f"{mark}{name:16}{(r['done'] if r['done'] is not None else 'none')!s:>6}{r['crash']:>6}{r['script']:>7}{r['shots']:>6}{r['compared']:>9,}{r['different']:>5}"
                  f"{r['free']:>9.1f}{r['dropped']:>8}{r['seconds'] or 0:>6}  {r['link']} {r['mods']}{'  FAIL' if r['fail'] else ''}")
    for name, r in seen.items():
        if r and r['faults']:
            print(f"{name}: {len(r['faults'])} problem lines, first: {r['faults'][0]}")
