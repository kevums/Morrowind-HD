"""The text results of a function run, or a comparison of two: python -B steps.py NAME [OTHER] [--all]
Prints the DUMP / SEEN / STATE / UI lines per step; with two runs only the ones that differ."""
import difflib
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2] / 'openmw-ps3'
KEEP = ('DUMP', 'SEEN', 'STATE', 'SAVED', 'LOADED', 'FAIL', 'DONE', 'NOTE')


def lines(name):
    run = json.loads((HERE / 'out' / name / 'run.json').read_text())
    text = (ROOT / run['run'] / 'TTY.log').read_bytes().replace(b'\0', b'').decode('utf-8', 'replace')
    out = []
    for line in text.splitlines():
        at = line.find('[P536] ')
        if at >= 0 and line[at + 7:].split(' ')[0] in KEEP:
            out.append(line[at + 7:].rstrip())
        elif re.search(r'Lua error|not available|std::bad_alloc|Fatal error', line):
            out.append('ERROR ' + line[:300])
    return out


names = [a for a in sys.argv[1:] if a != '--all']
if len(names) == 1:
    print('\n'.join(lines(names[0])))
else:
    a, b = map(lines, names)
    same = sum(1 for x, y in zip(a, b) if x == y)
    print(len(a), 'against', len(b), 'lines;', same, 'equal in place')
    for tag, i, j, k, l in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if tag != 'equal':
            for x in a[i:j]:
                print('-', x[:700])
            for y in b[k:l]:
                print('+', y[:700])
