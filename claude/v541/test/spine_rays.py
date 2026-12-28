"""Which surface does each pixel around the spine show, old book and new, from many eye places? Counts the cream inner walls and see-through pixels.
One pixel is one ray at the raster of a 1080p over-under eye (1920x540 for a 90 degree wide picture)."""
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import sys
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'reader'))
import build_reader as R


def book(edited, grip, single, turn=None):
    space, kept = R.generator(edited), []
    space['encode'] = lambda shapes, transform: kept.append((shapes, transform))
    space['folio'].__globals__['encode'] = space['encode']
    space['folio'](grip, turn, False, single)
    shapes, transform = kept[0]
    tris, kind = [], []
    for n, s in enumerate(shapes):
        for quad, _ in s.faces:
            p = [np.array(transform(*v)) for v in quad]
            # an inner wall: both x of the quad at the hinge and it runs from bottom to top
            wall = s.texture == 'fore_edge' and all(abs(v[0]) < .1 for v in quad)
            for t in ((0, 1, 2), (0, 2, 3)):
                tris.append([p[i] for i in t]); kind.append(1 if wall else 2 if s.name == 'Bound spine' else 3 if s.texture.startswith('leaf') else 4)
    o = np.array(transform(0, 0, .14))
    axes = [np.array(transform(*v)) - o for v in ((1, 0, .14), (0, 1, .14), (0, 0, 1.14))]
    ends = [np.array(transform(0, y, .14)) for y in (-4.9, 4.9)]
    return np.array(tris), np.array(kind), o, axes, ends


def view(job):
    edited, grip, single, ex, ey, ez = job
    T, kind, o, (ax, ay, az), ends = book(edited, grip, single)
    eye = o + ex * ax + ey * ay + ez * az
    f = o - eye; f /= np.linalg.norm(f)
    r = np.cross(f, ay); r /= np.linalg.norm(r); u = np.cross(r, f)
    if np.dot(r, ax) < 0: r = -r
    seen = [0, 0, 0]
    y0, y1 = sorted(np.dot(e - eye, u) / np.dot(e - eye, f) for e in ends)
    rows = np.arange(np.ceil(y0 * 480), y1 * 480) + .5          # 540 rows; the picture is squeezed to half its height
    a, b = [(np.dot(e - eye, r) / np.dot(e - eye, f), np.dot(e - eye, u) / np.dot(e - eye, f)) for e in ends]
    rays = []
    for row in rows:
        y = row / 480; x = a[0] + (b[0] - a[0]) * (y - a[1]) / (b[1] - a[1])
        for c in np.arange(np.floor(x * 960) - 14, np.floor(x * 960) + 15): rays.append(f + (c + .5) / 960 * r + y * u)
    D = np.array(rays)
    best = np.full(len(D), np.inf); what = np.zeros(len(D), int)
    for (p, q, s), k in zip(T, kind):
        e1, e2 = q - p, s - p
        n = np.cross(e1, e2)
        den = -(D @ n)
        ok = den > 1e-12                                        # back faces are not drawn
        t = np.where(ok, np.dot(eye - p, n) / np.where(ok, den, 1), np.inf)
        w = np.cross(eye - p, D)
        U, V = (w @ e2) / np.where(ok, den, 1), -(w @ e1) / np.where(ok, den, 1)
        hit = ok & (t > 0) & (U >= 0) & (V >= 0) & (U + V <= 1) & (t < best)
        best[hit], what[hit] = t[hit], k
    wall = (what == 1).reshape(len(rows), -1)
    hist = np.bincount(what, minlength=5)
    return job, int(wall.sum()), int(wall.any(1).sum()), len(rows), int(hist[0]), int(hist[2]), int(hist[4])


if __name__ == '__main__':
    places = [(x, y, z) for x in (-6, -4, -3, -2, -1.2, -.6, 0, .6, 1.2, 2, 3, 4, 6) for y in (-12, -5, 0) for z in (9, 17)]
    jobs = [(e, g, False, *p) for e in (False, True) for g in ('one', 'two') for p in places]
    with ProcessPoolExecutor(8) as pool:
        out = list(pool.map(view, jobs, chunksize=6))
    for e in (False, True):
        mine = [o for o in out if o[0][0] == e]
        dotted = [o for o in mine if 0 < o[2] < o[3]]
        print('new' if e else 'old', 'views', len(mine), '| with wall pixels', sum(o[1] > 0 for o in mine), '| dotted (some rows only)', len(dotted),
              '| wall pixels', sum(o[1] for o in mine), '| see-through', sum(o[4] for o in mine), '| cover or board at the spine', sum(o[6] for o in mine), '| strip', sum(o[5] for o in mine))
    print('old, one hand, y=-5 z=17, rows with wall by eye x:', {o[0][3]: f'{o[2]}/{o[3]}' for o in out if o[0][:3] == (False, 'one', False) and o[0][4:] == (-5, 17)})
