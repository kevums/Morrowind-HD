"""Codex's fixture for the 5.35 solver (splitscreen/perf/lab/helm535) run on the collision.lua of 5.36.

  python -B claude/v536/boat/lua/codex.py

Its worlds have no core.ps3HullSweep, so this covers the way back to the rays of 5.35, against 5.34 as the control.
"""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
WORK = HERE.parents[3]
LAB = WORK / 'splitscreen/perf/lab'
sys.path[:0] = [str(LAB), str(LAB / 'refresh/mods')]
from helm535 import test as codex

FILE = WORK / 'claude/v536/mods/files/watercraft/content/scripts/Watercraft/collision.lua'
stock, files = codex.assets()
found = [p for p in (WORK / 'claude/v536/mods/files').rglob('collision.lua')]
mine = found[0].read_bytes()
assert mine != files[codex.trial.COLLISION] and len(found) == 1
for mode in ('batch', 'no-plan', 'bad-plan', 'vanilla'):
    codex.run(stock, {**files, codex.trial.COLLISION: mine}, mode)
print('PASS', codex.trial.digest(mine), found[0].relative_to(WORK))
