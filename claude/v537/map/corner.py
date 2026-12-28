"""The lit corner of the raw small maps of a run, one row per serial, untouched pixels in violet.
python -B claude/v537/map/corner.py RUN|FOLDER OUT.jpg [SERIAL[=NAME] ...]"""
import sys
from pathlib import Path

from PIL import Image, ImageDraw

RUNS = Path(__file__).resolve().parents[2] / 'v536/run/out'
folder = RUNS / sys.argv[1] / 'maps'
if not folder.is_dir():
    folder = Path(sys.argv[1])
names = dict((a.split('=') + [''])[:2] for a in sys.argv[3:])
files = {}
for p in sorted(folder.glob('claude-map-*.rgba')):
    s, a = p.stem.split('-')[2:4]
    if not names or s in names:
        files.setdefault(s, []).append((a, p))
cell = 170
wide = max(map(len, files.values()))
im = Image.new('RGB', (cell * wide, (cell + 14) * len(files)), (30, 30, 30))
d = ImageDraw.Draw(im)
for row, (s, shots) in enumerate(files.items()):
    pictures, boxes = [], []
    for a, p in shots:
        data = p.read_bytes()
        n = round((len(data) / 4) ** .5)
        px = [data[i:i + 4] for i in range(0, len(data), 4)]
        hit = [i for i, v in enumerate(px) if v != b'\0\0\0\xff']
        if hit:
            boxes.append((min(i % n for i in hit), min(hit) // n, max(i % n for i in hit) + 1, max(hit) // n + 1))
        pic = Image.new('RGB', (n, n))
        pic.putdata([(70, 0, 90) if v == b'\0\0\0\xff' else tuple(min(255, 2 * c) for c in v[:3]) for v in px])
        pictures.append((a, pic, len(hit)))
    if not boxes:
        continue
    box = min(b[0] for b in boxes), min(b[1] for b in boxes), max(b[2] for b in boxes), max(b[3] for b in boxes)
    side = max(box[2] - box[0], box[3] - box[1])
    for k, (a, pic, hit) in enumerate(pictures):
        part = pic.crop((box[0], box[1], box[0] + side, box[1] + side)).resize((cell - 4, cell - 4), Image.NEAREST)
        im.paste(part, (k * cell, row * (cell + 14) + 14))
        d.text((k * cell + 2, row * (cell + 14) + 1), f'{names.get(s) or s} #{a}: {hit} px', fill=(255, 255, 0))
im.save(sys.argv[2], quality=88)
print(sys.argv[2], im.size)
