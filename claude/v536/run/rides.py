"""Summarise one or more runs of go.py: python -B claude/v536/run/rides.py NAME..."""
import csv
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2] / 'openmw-ps3'
BAD = re.compile(r' E\]| F\]|Traceback|Lua error|PANIC|bad_alloc|Unhandled exception|runtime error|Error in script|terminate called|Abort called|ended without its own end line', re.I)


def load(name):
    record = json.loads((HERE / 'out' / name / 'run.json').read_text())
    data = ROOT / record['run'].replace('\\', '/')
    tty = (data / 'TTY.log').read_text(errors='replace').splitlines()
    session = (data / 'openmw-ps3-session.log').read_text(errors='replace').splitlines()
    return record, data, tty, session


def fields(line):
    return dict(re.findall(r'(\w+)=(\S+)', line))


def table(data, tty):
    """Milliseconds per frame of the main phases, for each 90-frame window, with the step it fell in."""
    rows = list(csv.DictReader((data / 'openmw-ps3-performance.tsv').open(), delimiter='\t'))
    keys = ['mean_frame_us', 'worst_frame_us', 'lua_sync', 'lua_start', 'lua_finish', 'physics', 'rendering', 'gui',
            'mechanics', 'scripts', 'flip_wait_us']
    print('   frames ' + ' '.join(f'{k[:10]:>10}' for k in keys))
    for r in rows:
        print(f"   {r['frames']:>6} " + ' '.join(f'{float(r[k]) / 1000:10.2f}' for k in keys))


def show(name, sections=False):
    record, data, tty, session = load(name)
    print('==', name, 'link', record['link'], 'plan', record['plan'], 'switches', record['switches'], data.name)
    for line in tty:
        at = line.find('[P536] ')
        if at >= 0:
            text = line[at + 7:]
            if text.startswith(('FRAMES', 'MOTION', 'SEGMENTS', 'DONE', 'FAIL', 'RAW')) or sections and text.startswith('SECTIONS'):
                print('  ', text[:600])
        elif any(k in line for k in ('[PS3Hull', '[PS3HullSweep]', '[PS3HullPlan]', 'HULL_')):
            print('  ', line[line.find('['):][:300])
    if '--table' in sys.argv:
        table(data, tty)
    issues = [s for s in tty if BAD.search(s) and 'glDisablei' not in s]
    print('   problems', len(issues), *(s[:260] for s in issues[:8]), sep='\n     ')
    failed = [s for s in session if 'event=allocation_failed ' in s or 'event=refused_draw ' in s]
    print('   allocation failures and refused draws:', len(failed))


if __name__ == '__main__':
    names = [a for a in sys.argv[1:] if not a.startswith('-')]
    for item in names:
        show(item, '--sections' in sys.argv)
