from pathlib import Path
import sys
W=Path(__file__).resolve().parents[3]
sys.path[:0]=[str(W/'claude/v536/run'),str(W/'claude/v536/mods'),str(W/'splitscreen/perf/lab'),str(W/'splitscreen/perf'),str(W/'splitscreen')]
import make
from wake.test import parse
for p in sorted((W/'claude/v541/reader/stage').rglob('*.lua')): parse(p.name,p.read_bytes()); print('compiled',p.name)
