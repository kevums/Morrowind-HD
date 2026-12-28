"""What the draws that survive in a bad raw map have in common.   python -B traits.py TEXT MAPS SERIAL ATTEMPT

A draw counts as surviving when the bad picture shows something within a pixel of its origin that equals the good one, as lost when
the bad picture is black there and the good one is not."""
from collections import Counter
import sys
from pathlib import Path
import lost
import raw

shots = lost.read(Path(sys.argv[1]).read_text(errors='replace'))
found = raw.pictures(Path(sys.argv[2]))
serial, attempt = int(sys.argv[3]), int(sys.argv[4])
head, draws = shots[serial, attempt]
bad, good = found[serial][attempt], max(found[serial].values(), key=lambda q: raw.share(q, 0))
size, p = bad.width, head['p']
alive, dead = [], []
for k, d in enumerate(draws):
    x, y, z = map(float, d['pos'].split(','))
    px, py = int((x * p[0] + p[1]) * size / 2 + size / 2), int(size / 2 - (y * p[2] + p[3]) * size / 2)
    if not (1 <= px < size - 1 and 1 <= py < size - 1):
        continue
    d = dict(d, k=k, px=(px, py), gslot=int(d['g'], 16) & 0xffff, ggen=int(d['g'], 16) >> 16, tslot=int(d['t'], 16) & 0xffff, tgen=int(d['t'], 16) >> 16)
    a, b = bad.getpixel((px, py)), good.getpixel((px, py))
    if max(b) == 0:
        continue
    if max(a) == 0:
        dead.append(d)
    elif max(abs(u - v) for u, v in zip(a, b)) <= 6:
        alive.append(d)
print(f'serial {serial} attempt {attempt}: {len(alive)} alive, {len(dead)} lost')
for key in ('n', 'gslot', 'ggen', 'tslot', 'tgen', 'k'):
    for label, some in (('alive', alive), ('lost', dead)):
        v = sorted(int(d[key]) for d in some)
        if v:
            print(f'  {key:6s} {label:5s} ' + ' '.join(str(v[min(len(v) - 1, len(v) * q // 10)]) for q in range(0, 11)))
for key in ('p', 'z', 'f', 'cull', 'blend', 'at', 'cm', 'lights'):
    print(f'  {key:6s} alive {dict(Counter(d[key] for d in alive))}  lost {dict(Counter(d[key] for d in dead))}')
ta, td = Counter(d['t'] for d in alive), Counter(d['t'] for d in dead)
print('  textures only alive', {t: n for t, n in ta.items() if t not in td}, '\n  both', {t: (n, td[t]) for t, n in ta.items() if t in td})
print('  textures only lost', len([t for t in td if t not in ta]), 'of', len(td))
ga, gd = Counter(d['g'] for d in alive), Counter(d['g'] for d in dead)
print('  geometries only alive', len([t for t in ga if t not in gd]), 'both', {t: (n, gd[t]) for t, n in ga.items() if t in gd}, 'only lost', len([t for t in gd if t not in ga]))
