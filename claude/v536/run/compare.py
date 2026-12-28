"""Pictures of two runs side by side: share of pixels that differ inside the window, and where.
  python -B claude/v536/run/compare.py OLD NEW [LEFT TOP RIGHT BOTTOM]      (names of runs with a shots folder)"""
from pathlib import Path
import sys
from PIL import Image, ImageChops
OUT = Path(__file__).resolve().parent / 'out'
box = tuple(map(int, sys.argv[3:7])) if len(sys.argv) > 6 else (105, 82, 1175, 630)
a, b = (sorted((OUT / n / 'shots').glob('*.jpg')) for n in sys.argv[1:3])
names = {f.name: f for f in b}
for f in a:
    if f.name not in names:
        print('missing in new:', f.name); continue
    x, y = (Image.open(p).convert('RGB') for p in (f, names[f.name]))
    if x.size != y.size:
        print(f.name, 'sizes', x.size, y.size); continue
    d = ImageChops.difference(x.crop(box), y.crop(box)).convert('L')
    h = d.histogram(); n = sum(h)
    big = d.point(lambda v: 255 if v > 40 else 0).getbbox()
    print(f'{f.name:28s} over24 {100*sum(h[24:])/n:.3f} %  largest {max(i for i, v in enumerate(h) if v)}  box {big}')
for name in names.keys() - {f.name for f in a}:
    print('only in new:', name)
