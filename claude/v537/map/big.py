"""Enlarged raw maps, one row for each serial.   python -B claude/v537/map/big.py RUN|FOLDER OUT.png [SERIAL...] [--crop]

--crop cuts to the part that is filled in any of the eight. Colours three times as bright, so that dark and missing can be told apart."""
import sys
from pathlib import Path
from PIL import Image, ImageDraw
import raw

SIDE = 192


def main():
    args = [a for a in sys.argv[1:] if a != '--crop']
    folder = raw.OUT / args[0] / 'maps'
    found = raw.pictures(folder if folder.is_dir() else Path(args[0]))
    wanted = [int(a) for a in args[2:]] or list(found)
    rows = []
    for serial in wanted:
        shots = found.get(serial, {})
        box = None
        for s in shots.values():
            b = s.getbbox()
            if b:
                box = b if box is None else (min(box[0], b[0]), min(box[1], b[1]), max(box[2], b[2]), max(box[3], b[3]))
        row = Image.new('RGB', (8 * (SIDE + 4) + 40, SIDE + 4), (90, 60, 90))
        ImageDraw.Draw(row).text((4, 80), str(serial), fill='white')
        for n, s in shots.items():
            c = s.crop(box) if box and '--crop' in sys.argv else s
            k = min(SIDE / c.width, SIDE / c.height)
            c = c.resize((max(1, int(c.width * k)), max(1, int(c.height * k))), Image.NEAREST).point(lambda v: min(255, v * 3) if v else 0)
            row.paste(c, (40 + (n - 1) * (SIDE + 4) + 2, 2))
        rows.append(row)
    sheet = Image.new('RGB', (rows[0].width, rows[0].height * len(rows)))
    for i, r in enumerate(rows):
        sheet.paste(r, (0, i * r.height))
    sheet.save(args[1])
    print(sheet.size, wanted)


if __name__ == '__main__':
    main()
