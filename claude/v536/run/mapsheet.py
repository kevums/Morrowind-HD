"""The small map of every picture of one or more runs, side by side: python -B claude/v536/run/mapsheet.py OUT.jpg RUN [RUN ...]"""
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw

O = Path('H:/OpenMW PS3/claude/v536/run/out')


def cut(f, display):
    im = Image.open(f).convert('RGB')
    w, h = im.size
    if display in ('ou', 'ou720'):
        im = im.crop((0, 0, w, h // 2)).resize((w, h))
    if display in ('sbs', 'sbs720'):
        im = im.crop((0, 0, w // 2, h)).resize((w, h))
    box = (.935, .885, .995, .992) if display in ('1080p', 'ou', 'sbs', 'packed') else (.915, .865, .995, .992)
    return im.crop((int(w * box[0]), int(h * box[1]), int(w * box[2]), int(h * box[3])))


def main():
    out, names = sys.argv[1], sys.argv[2:]
    rows = []
    for name in names:
        display = '720p'
        if (O / name / 'run.json').is_file():
            display = json.loads((O / name / 'run.json').read_text())['display']
        rows.append((name, display, sorted((O / name / 'shots').glob('*.jpg'))))
    w, cols = 150, 13
    height = sum(-(-max(1, len(s)) // cols) for _, _, s in rows) * (w + 16) + 16 * len(rows)
    sheet = Image.new('RGB', (cols * w, height))
    d = ImageDraw.Draw(sheet)
    y = 0
    for name, display, shots in rows:
        d.text((2, y + 2), f'{name} {display} {len(shots)}', fill='yellow')
        y += 16
        for n, f in enumerate(shots):
            x, yy = n % cols * w, y + n // cols * (w + 16)
            c = cut(f, display).resize((w - 4, w - 4), Image.LANCZOS)
            sheet.paste(c, (x, yy + 14))
            d.text((x + 2, yy + 1), f.stem, fill='white')
        y += -(-max(1, len(shots)) // cols) * (w + 16)
    sheet.save(out, quality=92)
    print(out, sheet.size)


main()
