"""One picture of all pictures of a run: python -B sheet.py NAME [COLUMNS] [WIDTH] [FIRST LAST] -> out/NAME/sheet.jpg"""
import sys
from pathlib import Path
from PIL import Image, ImageDraw

out = Path(__file__).resolve().parent / 'out' / sys.argv[1]
columns, width = (int(sys.argv[2]) if len(sys.argv) > 2 else 4), (int(sys.argv[3]) if len(sys.argv) > 3 else 400)
files = sorted((out / 'shots').glob('*.jpg'))
if len(sys.argv) > 5:
    files = files[int(sys.argv[4]) - 1:int(sys.argv[5])]
images = [Image.open(f) for f in files]
height = max(round(i.height * width / i.width) for i in images)
rows = -(-len(images) // columns)
sheet = Image.new('RGB', (columns * width, rows * (height + 14)))
draw = ImageDraw.Draw(sheet)
for n, (f, image) in enumerate(zip(files, images)):
    x, y = n % columns * width, n // columns * (height + 14)
    sheet.paste(image.convert('RGB').resize((width, round(image.height * width / image.width)), Image.LANCZOS), (x, y + 14))
    draw.text((x + 3, y + 1), f.stem, fill='yellow')
target = out / f"sheet{'-' + sys.argv[4] if len(sys.argv) > 5 else ''}.jpg"
sheet.save(target, quality=88)
print(target, sheet.size, len(images))
