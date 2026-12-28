"""Put a line into the list of queue.sh while it runs: python -B claude/v536/run/queue_add.py BEFORE_NAME "new line"
The new line goes before the line of the run BEFORE_NAME. The file is replaced in one step, so queue.sh never reads half of it."""
import os
from pathlib import Path
import sys

LIST = Path(__file__).resolve().parent / 'queue-davit.txt'
before, line = sys.argv[1:]
lines = LIST.read_text().split('\n')
at = [k for k, text in enumerate(lines) if before in text.split()[:3]]
assert len(at) == 1, (before, at)
lines.insert(at[0], line)
new = LIST.with_name('queue.new')
new.write_text('\n'.join(lines), newline='\n')
os.replace(new, LIST)
for k in range(max(0, at[0] - 2), at[0] + 3):
    print(k + 1, lines[k][:120])
