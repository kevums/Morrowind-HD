"""Builds the DIAGNOSTIC renderer of claude/v537/map/diag.py (WSL); never for a package.

  python3 -B claude/v537/map/build_diag.py NAME          NAME like splitscreen-backend-537-mapdiag-a
  python3 -B claude/v537/map/build_diag.py NAME --check  only verify an existing unit

The builder first compiles the unchanged renderer and compares it with the shipped object, then the edited one. The unit
starts from the same object as Codex's splitscreen-backend-526-bridge535a and takes its place in a link.
"""
from pathlib import Path
import sys
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path[:0] = [str(HERE), str(HERE.parent / 'queue'), str(ROOT / 'splitscreen'), str(ROOT / 'splitscreen/perf'), str(ROOT / 'splitscreen/perf/lab')]
import diag
import fit
import common
from bridge535.build import delta


def main():
    name, compiler, stock = sys.argv[1], common.backend, common.stage
    shipped = fit.SHIPPED.read_bytes()
    code = diag.transform(shipped.decode()).encode()

    def stage():
        _, _, headers = stock()
        return code, delta(compiler.SOURCE, compiler.BASE.read_bytes(), code), headers

    with common.base526.rebase(), patch.object(compiler, 'stage', stage):
        if '--check' not in sys.argv:
            compiler.build(name)
        print(name, compiler.verify(name)['after_sha256'])


if __name__ == '__main__':
    assert __debug__
    main()
