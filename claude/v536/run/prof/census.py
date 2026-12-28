"""Script heap census of a go.py run: python -B prof/census.py RUN_NAME LINK_LABEL OUT.heap DELAY ["text to wait for"]
Takes it DELAY seconds after the text (default: the NPC schedule's first line, the world is up)."""
from pathlib import Path
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
name, label, out, delay, *text = sys.argv[1:]
link = HERE.parents[3] / 'openmw-ps3/artifacts/diagnostics' / ('psreal-balmora-delivery-v513-split520-' + label)
if name != '-':
    raise SystemExit(subprocess.call([sys.executable, '-B', str(HERE / 'at.py'), name, (text or ['[NPCSchedule PS3] hour source'])[0],
                                      sys.executable, '-B', str(HERE / 'census.py'), '-', label, out, delay]))
time.sleep(float(delay))
raise SystemExit(subprocess.call([sys.executable, '-B', str(HERE / 'luaheap.py'), 'take', str(link), out]))
