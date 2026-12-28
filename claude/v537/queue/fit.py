"""Codex's compact window-packet queue (splitscreen/perf/queue, splitscreen/perf/lab/prefix) on the renderer text of 5.35/5.36.

The originals are pinned to the renderer of 5.26. This tries their edits, one by one and unchanged, on the shipped text; every
edit still has to match exactly once and both field audits still have to pass. python -B claude/v537/queue/fit.py [OUT]
"""
from hashlib import sha256
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / 'splitscreen'), str(ROOT / 'splitscreen/perf')]
from perf.queue import compact
from perf.lab.prefix import typed

DIAG = ROOT / 'openmw-ps3/artifacts/diagnostics'
SHIPPED = DIAG / 'splitscreen-backend-526-bridge535a/backend.cpp'
SHA = '20f02b6d6aedb89ebc7564f6d7e9f0139740539c0868db595d86f97e5b876ad2'


def both(code):
    """The text after the first transform (all packets compact), and after both (the first 53 as they were)."""
    if sha256(code.encode()).hexdigest() != SHA:
        raise ValueError('Not the shipped renderer text')
    first, second = compact.PARENT, typed.PARENT
    compact.PARENT = SHA
    try:
        middle = compact.transform(code)
        typed.PARENT = sha256(middle.encode()).hexdigest()
        return middle, typed.transform(code)
    finally:
        compact.PARENT, typed.PARENT = first, second


def transform(code):
    return both(code)[1]


if __name__ == '__main__':
    text = SHIPPED.read_bytes().decode()
    out = transform(text)
    print('fits:', len(text.splitlines()), '->', len(out.splitlines()), 'lines,', sha256(out.encode()).hexdigest())
    if len(sys.argv) > 1:
        Path(sys.argv[1]).write_bytes(out.encode())
