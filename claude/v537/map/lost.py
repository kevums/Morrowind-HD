"""Which draws are missing in a bad picture: matches the draw list with the raw pictures of a mapboth run.

    python -B claude/v537/map/lost.py TTY.log|- MAPS_FOLDER [SERIAL...]

For each serial with a bad picture: every draw whose origin lies on the map, in order, with what stands at its place in the bad and in
the good picture (the fullest of the eight). Black at that place in both: '-'."""
from collections import Counter
import re
import sys
from pathlib import Path
from PIL import ImageChops
import raw

KEYS = 'cap i p ok why n z f cull blend at cm lights pos depth near far vp g t'.split()
DRAW = re.compile(r'MAPDRAW (\d+) (\d+) p=(\d+) ok=(\d+) why=(\d+) n=(\d+) z=(\d+) f=(\d+) cull=(\d+) blend=(\d+) at=(\d+) cm=(\d+) '
                  r'lights=(\d+) at=(\S+) depth=(\S+) near=(\S+) far=(\S+) vp=(\S+) g=(\w+) t=(\w+)')


def read(text):
    """{(serial, attempt): (head, [draws])}"""
    shots, head, draws = {}, None, []
    for line in text.splitlines():
        if m := re.search(r'MAPSHOT (\d+) draws=(\d+) refused=(\d+) p=(\S+) z=(\S+)', line):
            head, draws = dict(cap=int(m[1]), draws=int(m[2]), refused=int(m[3]), p=[float(v) for v in m[4].split(',')],
                               z=[float(v) for v in m[5].split(',')]), []
        elif m := DRAW.search(line):
            draws.append(dict(zip(KEYS, m.groups())))
        elif m := re.search(r'MAPRAW (\d+) (\d+)', line):
            if head:
                shots[int(m[1]), int(m[2])] = (head, draws)
            head = None
    return shots


def main():
    name, folder = sys.argv[1], Path(sys.argv[2])
    text = sys.stdin.buffer.read() if name == '-' else Path(name).read_bytes()
    shots, found = read(text.decode('ascii', 'replace')), raw.pictures(folder)
    wanted = [int(a) for a in sys.argv[3:]] or list(found)
    for serial in wanted:
        pictures = found[serial]
        good = max(pictures.values(), key=lambda q: raw.share(q, 0))   # the fullest one
        for attempt, picture in pictures.items():
            wrong = raw.share(ImageChops.difference(picture, good), 12)
            if wrong < .25 or (serial, attempt) not in shots:
                continue
            head, draws = shots[serial, attempt]
            size, p = picture.width, head['p']
            line, seen = [], []
            for d in draws:
                x, y, z = map(float, d['pos'].split(','))
                px = int((x * p[0] + p[1]) * size / 2 + size / 2)
                py = int(size / 2 - (y * p[2] + p[3]) * size / 2)
                if 0 <= px < size and 0 <= py < size:
                    a, b = picture.getpixel((px, py)), good.getpixel((px, py))
                    same = max(abs(u - v) for u, v in zip(a, b)) <= 12
                    seen.append((int(d['i']), '-' if max(b) == 0 else '+' if same else '.', float(d['depth']), d))
            marks = ''.join(s[1] for s in seen)
            print(f'serial {serial} attempt {attempt}: {wrong:.1f} % wrong, {head["draws"]} draws, {len(seen)} on the map; + place right, . wrong')
            for at in range(0, len(marks), 100):
                print('   ', marks[at:at + 100])
            right, bad = [s for s in seen if s[1] == '+'], [s for s in seen if s[1] == '.']
            for label, some in (('right', right), ('wrong', bad)):
                if some:
                    depth = sorted(s[2] for s in some)
                    print(f'    {label}: {len(some)}  draws {min(s[0] for s in some)}..{max(s[0] for s in some)}  depth {depth[0]:.4f} '
                          f'{depth[len(depth) // 2]:.4f} {depth[-1]:.4f}  programs '
                          + ' '.join(f'{k}:{n}' for k, n in sorted(Counter(s[3]['p'] for s in some).items())))


if __name__ == '__main__':
    main()
