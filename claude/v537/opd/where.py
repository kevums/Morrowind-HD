"""python -B where.py LABEL ADDRESS...: the function (section in game.map) that holds each address."""
import re
import sys
from pathlib import Path
DIAG = Path(__file__).resolve().parents[3] / 'openmw-ps3/artifacts/diagnostics'
wanted = [int(a, 16) for a in sys.argv[2:]]
found, name = {}, None
line = re.compile(r'^ (\.\S+)?\s+0x([0-9a-f]{16})\s+0x([0-9a-f]+) (.*)$')
with (DIAG / ('psreal-balmora-delivery-v513-split520-' + sys.argv[1]) / 'game.map').open(errors='replace') as f:
    for text in f:
        m = line.match(text)
        if m:
            begin, size = int(m[2], 16), int(m[3], 16)
            for a in wanted:
                if begin <= a < begin + size:
                    found[a] = (m[1] or name, a - begin, m[4].split('/')[-1].strip())
        elif text.startswith(' .'):
            name = text.strip()
for a in wanted:
    print(hex(a), *found.get(a, ('?',)))
