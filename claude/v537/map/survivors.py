"""Pixels that a bad raw map still shows, against the good one.   python -B survivors.py TEXT MAPS SERIAL ATTEMPT..."""
import sys
from pathlib import Path
import lost
import raw

shots = lost.read(Path(sys.argv[1]).read_text(errors='replace'))
found = raw.pictures(Path(sys.argv[2]))
serial = int(sys.argv[3])
for attempt in map(int, sys.argv[4:]):
    head, draws = shots[serial, attempt]
    bad, good = found[serial][attempt], max(found[serial].values(), key=lambda q: raw.share(q, 0))
    w = bad.width
    vis = {(x, y) for x in range(w) for y in range(w) if max(bad.getpixel((x, y))) > 0}
    exact = sum(bad.getpixel(q) == good.getpixel(q) for q in vis)
    near = sum(max(abs(u - v) for u, v in zip(bad.getpixel(q), good.getpixel(q))) <= 12 for q in vis)
    print('serial', serial, 'attempt', attempt, 'visible', len(vis), 'exactly as in the good picture', exact, 'nearly', near)
    if len(vis) < 60:
        print([(q, bad.getpixel(q), good.getpixel(q)) for q in sorted(vis)])
