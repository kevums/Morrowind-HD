"""Cream page-edge pixels beside the brown spine in the emulator's pictures, for each eye.   python -B spine_pixels.py RUN...
Spine: a run of 2 to 12 leather pixels between two paper pixels. Page edge: bluer than the darkened paper of the gutter (blue/red > .635; paper there is about .59)."""
from pathlib import Path
import sys
from PIL import Image
OUT = Path(__file__).resolve().parents[3] / 'claude/v536/run/out'
leather = lambda p: p[0] < 125 and p[0] > 1.45 * p[2] and p[0] - p[2] > 22 and p[0] > 1.3 * p[1]
paper = lambda p: p[0] > 110 and 1.2 < p[0] / max(p[2], 1) < 2.1 and p[0] >= p[1] >= p[2]
for run in sys.argv[1:]:
    for path in sorted((OUT / run / 'shots').glob('*.png')):
        im = Image.open(path).convert('RGB'); w, h = im.size; px = im.load(); said = []
        for eye, (a, b) in (('left', (0, h // 2)), ('right', (h // 2, h))):
            rows = edge = 0
            for y in range(a, b):
                x = w // 5
                while x < w * 4 // 5:
                    if not leather(px[x, y]): x += 1; continue
                    s = x
                    while leather(px[x, y]) and x < w - 9: x += 1
                    if 2 <= x - s <= 12 and all(paper(px[c, y]) for c in (*range(s - 8, s - 1), *range(x + 1, x + 8))):
                        rows += 1
                        ratio = lambda c: px[c, y][2] / px[c, y][0]
                        # against the paper two and three pixels further out: a page edge is a step in colour, not the gutter's shading
                        edge += ratio(s - 1) > (ratio(s - 3) + ratio(s - 4)) / 2 + .03 or ratio(x) > (ratio(x + 2) + ratio(x + 3)) / 2 + .03
                        break
            said.append(f'{eye} {edge}/{rows}')
        print(run, path.name, *said)
