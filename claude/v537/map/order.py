"""Lost and surviving draws in drawing order, grouped by texture.   python -B order.py TEXT MAPS SERIAL ATTEMPT [g]   (g: by geometry)"""
import sys
from pathlib import Path
import lost
import raw

shots = lost.read(Path(sys.argv[1]).read_text(errors='replace'))
found = raw.pictures(Path(sys.argv[2]))
serial, attempt = int(sys.argv[3]), int(sys.argv[4])
head, draws = shots[serial, attempt]
p, bad, good = head['p'], found[serial][attempt], max(found[serial].values(), key=lambda q: raw.share(q, 0))
half = bad.width / 2


def state(d):
    x, y, z = map(float, d['pos'].split(','))
    px, py = int((x * p[0] + p[1]) * half + half), int(half - (y * p[2] + p[3]) * half)
    if not (0 <= px < bad.width and 0 <= py < bad.width):
        return ' '
    a, b = bad.getpixel((px, py)), good.getpixel((px, py))
    return '-' if max(b) == 0 else '.' if max(a) == 0 else '+' if max(abs(u - v) for u, v in zip(a, b)) <= 6 else '?'


runs = []
for k, d in enumerate(draws):
    key = (d['g'] if sys.argv[5:] == ['g'] else d['t'], d['blend'], d['p'], d['n'] if sys.argv[5:] == ['g'] else '')
    if runs and runs[-1][0] == key:
        runs[-1][2] += state(d)
    else:
        runs.append([key, k, state(d)])
for key, k, s in runs:
    print(f'{k:4d} {key[0]:>7s} blend={key[1]} p={key[2]} {key[3]:>5s} {s}')
