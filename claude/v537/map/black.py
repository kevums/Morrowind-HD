"""Raw small maps: pixels untouched (the clear colour, opaque black), touched but black, all bytes zero, and lit, per picture.
python -B claude/v537/map/black.py RUN|FOLDER [SERIAL]"""
import sys
from collections import Counter
from pathlib import Path

OUT = Path(__file__).resolve().parents[2] / 'v536/run/out'
folder = OUT / sys.argv[1] / 'maps'
if not folder.is_dir():
    folder = Path(sys.argv[1])
rows = {}
for path in sorted(folder.glob('claude-map-*.rgba')):
    serial, attempt = path.stem.split('-')[2:4]
    data = path.read_bytes()
    pixels = Counter(data[i:i + 4] for i in range(0, len(data), 4))
    total = len(data) // 4
    untouched = pixels[b'\0\0\0\xff']
    zero = pixels[b'\0\0\0\0']
    dark = sum(n for p, n in pixels.items() if max(p[:3]) <= 12) - untouched - zero
    rows.setdefault(serial, []).append((attempt, untouched * 100 / total, zero * 100 / total, dark * 100 / total,
                                       100 - (untouched + zero + dark) * 100 / total))
for serial, shots in rows.items():
    if len(sys.argv) < 3 or sys.argv[2] == serial:
        print(serial, ' '.join(f'{a}:{u:.1f}/{z:.1f}/{d:.1f}/{l:.1f}' for a, u, z, d, l in shots))
