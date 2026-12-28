"""Read-only: what the function descriptor table of a finished link holds and what could go (Codex's analysis, any link).
python -B claude/v537/opd/audit.py LINK_LABEL"""
import json
from pathlib import Path
import sys
ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'splitscreen/perf/lab/descriptors'))
import compact as C
folder = C.DIAG / (C.PREFIX + sys.argv[1])
raw = C.Image((folder / 'game.elf').read_bytes())
assert C.sha(raw.buf) == json.loads((folder / 'result.json').read_bytes())['candidate_raw_sha256']
print(json.dumps(C.plan(raw)[2], indent=1))
