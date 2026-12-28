"""Generate original laid paper, fore-edge and blind-tooled calfskin textures."""
import math
import random

from PIL import Image, ImageDraw


def mottling(size, grid, rand):
    noise = Image.new("L", grid)
    noise.putdata([rand.randrange(256) for _ in range(grid[0] * grid[1])])
    return noise.resize(size, Image.Resampling.BICUBIC)


def paper(side):
    width, height = 256, 512
    size = width, height
    rand = random.Random(8109 if side == "left" else 5009)
    broad = mottling(size, (13, 23), rand).load()
    medium = mottling(size, (48, 69), rand).load()
    rows = [rand.uniform(-1.5, 1.5) for _ in range(height)]
    colors = []
    for y in range(height):
        for x in range(width):
            distance = min(x, width - 1 - x, y, height - 1 - y)
            gutter = x if side == "right" else width - 1 - x
            grime = 24 * math.exp(-distance / 4.3) + 34 * math.exp(-gutter / 12)
            grain = ((broad[x, y] - 128) * .054 + (medium[x, y] - 128) * .025
                     + rand.gauss(0, 1.4) + rows[y] + 0.6 * math.cos(y * 1.7))
            colors.append(tuple(round(c + grain - grime * weight) for c, weight
                                in ((231, .61), (212, .79), (169, .91))))
    image = Image.new("RGB", size)
    image.putdata(colors)
    return image


def leather():
    size = 256, 256
    rand = random.Random(4807)
    broad = mottling(size, (18, 18), rand).load()
    medium = mottling(size, (61, 61), rand).load()
    colors = []
    for y in range(256):
        for x in range(256):
            dist = min(x, 255-x, y, 255-y)
            light = (broad[x, y]-128)*.073 + (medium[x, y]-128)*.055 + rand.gauss(0, 3.2)
            wear = max(0, (5-dist)*2)
            colors.append(tuple(round(base + light + wear * gain)
                                for base, gain in ((86, 1.2), (48, .8), (31, .3))))
    image = Image.new("RGB", size)
    image.putdata(colors)
    pen = ImageDraw.Draw(image)
    for inset in (8, 12, 21):
        pen.rounded_rectangle((inset, inset, 255-inset, 255-inset), radius=3, outline=(56, 28, 19))
        pen.rounded_rectangle((inset+1, inset+1, 254-inset, 254-inset), radius=3, outline=(111, 67, 37))
    for x, y in ((25, 25), (230, 25), (25, 230), (230, 230)):
        pen.polygon(((x,y-6), (x+4,y), (x,y+6), (x-4,y)), outline=(132, 88, 45))
    return image


def edges():
    rand = random.Random(6836)
    size = 128, 64
    grain = mottling(size, (17, 7), rand).load()
    levels = [rand.uniform(-12, 10) for _ in range(size[1])]
    colors = []
    for y in range(size[1]):
        for x in range(size[0]):
            band = levels[y] - (9 if y % 7 == 0 else 0)
            tint = band + rand.gauss(0, 1.5) + (grain[x, y] - 128) * .05
            colors.append(tuple(round(c+tint) for c in (187, 161, 115)))
    image = Image.new("RGB", size)
    image.putdata(colors)
    return image


def write_materials(folder):
    folder.mkdir(parents=True, exist_ok=True)
    for side in ("left", "right"):
        sheet = paper(side)
        sheet.save(folder / f"leaf_{side}.tga")
    leather().save(folder / "binding.tga")
    edges().save(folder / "fore_edge.tga")
