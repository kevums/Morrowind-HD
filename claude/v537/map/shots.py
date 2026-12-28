"""Reads MAPSHOT/MAPDRAW lines of the diagnostic renderer.   cat TTY.log | tr -cd '...' | python -B shots.py - [FULL_CAPTURE]

One row per picture: the place it belongs to, draws, refused ones, height range of the camera, and how the draws spread over depth.
With a capture number: all its draws."""
import re
import sys

text = sys.stdin.read() if sys.argv[1] == '-' else open(sys.argv[1], encoding='latin-1').read()
full = int(sys.argv[2]) if len(sys.argv) > 2 else None
place, rows, cur = '?', [], None
for line in text.splitlines():
    m = re.search(r'\[P536\] STEP (\d+) (\w+)\s+(.*)', line)
    if m:
        place = f'{m.group(1)} {m.group(2)}'
        rows.append(('step', line[line.index('[P536]') + 7:][:110]))
    m = re.search(r'MAPSHOT (\d+) draws=(\d+) refused=(\d+) p=(\S+) z=(\S+)', line)
    if m:
        cur = dict(n=int(m.group(1)), draws=int(m.group(2)), refused=int(m.group(3)), z=[float(v) for v in m.group(5).split(',')], list=[])
        rows.append(('shot', cur))
    m = re.search(r'MAPDRAW (\d+) (\d+) (.*)', line)
    if m and cur is not None and int(m.group(1)) == cur['n']:
        cur['list'].append(dict(re.findall(r'(\w+)=(\S+)', m.group(3))))
    m = re.search(r'event=map_capture.* a=(\d+) b=(\d+)', line) or re.search(r'LOCAL_MAP_CAPTURE .*attempts=(\d+) published=(\d+)', line)
    if m:
        rows.append(('state', line[-60:]))
for kind, row in rows:
    if kind != 'shot':
        if full is None:
            print('  ', row)
        continue
    a, b = row['z']
    near, far = ((b + 1) / a, (b - 1) / a) if a else (0, 0)
    depth = [float(d['depth']) for d in row['list']]
    spread = [sum(1 for v in depth if lo <= v < lo + .1) for lo in (0, .1, .2, .3, .4, .5, .6, .7, .8, .9)]
    if full is None or full == row['n']:
        print(f"SHOT {row['n']}: draws {row['draws']} refused {row['refused']} listed {len(row['list'])} near {-near:.0f} far {-far:.0f} "
              f"depth<0 {sum(1 for v in depth if v < 0)} tenths {spread} >1 {sum(1 for v in depth if v > 1)} "
              f"programs {sorted(set(d['p'] for d in row['list']))} z/write {sorted(set(d['z'] + '/' + d['f'] for d in row['list']))}")
    if full == row['n']:
        for n, d in enumerate(row['list'], 1):
            print(n, ' '.join(f'{k}={v}' for k, v in d.items()))
