"""Raw small maps of a mapshots run: which of the eight pictures in a row differ.   python -B claude/v537/map/raw.py RUN|FOLDER [SHEET.jpg]

Serial = one arrival's map; attempt 1 to 8 = consecutive frames. Prints the share of pixels that are not black, and how many pixels
differ from the last attempt."""
import re
import sys
from pathlib import Path
from PIL import Image, ImageChops, ImageOps

OUT = Path(__file__).resolve().parents[2] / 'v536/run/out'


def share(image, above):
    """Per cent of the pixels with a channel above the limit."""
    r, g, b = image.split()
    light = ImageChops.lighter(ImageChops.lighter(r, g), b).histogram()
    return sum(light[above + 1:]) * 100 / (image.width * image.height)


def pictures(folder):
    found = {}
    for path in folder.glob('claude-map-*.rgba'):
        serial, attempt = map(int, re.fullmatch(r'claude-map-(\d+)-(\d+)', path.stem).groups())
        data = path.read_bytes()
        side = round((len(data) / 4) ** .5)
        if len(data) != side * side * 4 or not data:   # still being written
            continue
        found.setdefault(serial, {})[attempt] = ImageOps.flip(Image.frombytes('RGBA', (side, side), data).convert('RGB'))
    return dict(sorted(found.items()))


def main():
    folder = OUT / sys.argv[1] / 'maps'
    found = pictures(folder if folder.is_dir() else Path(sys.argv[1]))
    for serial, shots in found.items():
        shots = [shots[n] for n in sorted(shots)]
        filled = ' '.join(f'{share(s, 0):5.1f}' for s in shots)
        other = ' '.join(f'{share(ImageChops.difference(s, shots[-1]), 12):5.1f}' for s in shots)
        print(f'{serial:3d} {shots[0].width}px  filled % {filled}   differs from the last % {other}')
    if len(sys.argv) > 2 and found:
        side = max(s.width for shots in found.values() for s in shots.values()) + 4
        sheet = Image.new('RGB', (8 * side, len(found) * side), (90, 90, 90))
        for row, shots in enumerate(found.values()):
            for attempt, shot in shots.items():
                sheet.paste(shot, ((attempt - 1) * side + 2, row * side + 2))
        sheet.save(sys.argv[2], quality=90)


if __name__ == '__main__':
    main()
