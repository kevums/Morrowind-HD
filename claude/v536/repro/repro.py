"""Relink 5.35 (tide535a) from its verified inputs under a fresh label and compare every hash.

Nothing is compiled. The point is to prove that this machine still reproduces the shipped
executable before any 5.36 unit exists, so that every later difference is ours.
"""
from pathlib import Path
import json
import sys

LAB = Path(__file__).resolve().parents[3] / 'splitscreen/perf/lab'
sys.path.insert(0, str(LAB))
from tide535 import build as tide
from tide535.build import DIAG, PREFIX, digest, read

SHIPPED = 'dab5440b2fa26532b2f81211f6b5eba102f2c873eb3b9b13f3ce0d70ff94207a'


def main(label):
    source = DIAG / (PREFIX + 'tide535a')
    target = DIAG / (PREFIX + label)
    old = read(source / 'result.json')
    assert old['eboot_sha256'] == digest(source / 'EBOOT.BIN') == SHIPPED
    if not target.exists():
        with tide.selection(DIAG / 'splitscreen-game-535-tide-a') as linker:
            linker.link(label)
    new = read(target / 'result.json')
    keys = sorted(k for k in old.keys() | new.keys() if old.get(k) != new.get(k))
    print('keys that differ from tide535a:', keys)
    for name in ('EBOOT.BIN', 'eh-tables.bin', 'game.elf'):
        a, b = (digest(f / name) for f in (source, target))
        print(name, 'same' if a == b else 'DIFFERENT', a, b)
    print('candidate_linked', old['candidate_linked_sha256'] == new['candidate_linked_sha256'],
          'raw', old['candidate_raw_sha256'] == new['candidate_raw_sha256'])


if __name__ == '__main__':
    assert __debug__
    main(sys.argv[1])
