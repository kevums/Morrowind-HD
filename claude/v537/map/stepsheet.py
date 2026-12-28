"""The small maps of a mapstep run: standing still above, after a step on foot below.   python -B claude/v537/map/stepsheet.py RUN [OUT.jpg]"""
from pathlib import Path
import sys
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[3]
run = sys.argv[1]
out = Path(sys.argv[2]) if len(sys.argv) > 2 else Path(__file__).with_name(f'step-{run}.jpg')
files = sorted((ROOT / 'claude/v536/run/out' / run / 'shots').glob('*.jpg'))
side = 230
sheet = Image.new('RGB', (side * ((len(files) + 1) // 2), (side + 14) * 2), (60, 0, 60))
draw = ImageDraw.Draw(sheet)
for i, file in enumerate(files):
    picture = Image.open(file).convert('RGB')
    w, h = picture.size
    piece = picture.crop((int(w * .9335), int(h * .889), int(w * .994), int(h * .986))).resize((side - 4, side - 4))
    x, y = i // 2 * side, i % 2 * (side + 14)
    sheet.paste(piece.point(lambda v: min(255, int(v * 2.2))), (x, y + 14))
    draw.text((x + 3, y + 1), file.stem, fill=(255, 255, 0))
sheet.save(out, quality=90)
print(out, sheet.size, len(files), 'pictures')
