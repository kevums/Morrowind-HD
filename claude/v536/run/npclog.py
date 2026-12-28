"""What NPC Schedule itself wrote in a run (the emulator's copy has its log switched on): counts per kind, optionally per section.

    python -B claude/v536/run/npclog.py NAME|live [--sections]      a section ends at every [P536] MARK / HOUR / GOTO / CROWD line
"""
import json
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import aim
import go

name = sys.argv[1]
if name == 'live':
    with aim.shared(go.solo.HDD.parent / 'log/TTY.log') as f:
        text = f.read().decode('utf-8', 'replace')
else:
    run = json.loads((go.OUT / name / 'run.json').read_text(encoding='utf-8'))['run']
    text = (Path(go.solo.ROOT) / run / 'TTY.log').read_bytes().decode('utf-8', 'replace')
KIND = re.compile(r'\[(NPCSchedule G|NPCSch N|NPCSch P)\](.*)')


def kind(tag, rest):
    words = rest.replace('\t', ' ').split()
    if tag == 'NPCSch N':
        words = words[1:]    # the person's id
    line = ' '.join(words)
    return tag[-1] + ': ' + re.split(r'[:0-9(]| for | at | home$', line)[0].strip()[:44]


total, section, title = Counter(), Counter(), 'start'
for line in text.replace('\0', '').replace('\r', '').split('\n'):
    m = KIND.search(line)
    if m:
        k = kind(m[1], m[2]); total[k] += 1; section[k] += 1
        continue
    if '--sections' in sys.argv:
        m = re.search(r'\[P536\] ((?:MARK|HOUR|GOTO|CROWD|SAVED|LOADED|FOLK)[^\n]{0,40})', line)
        if m:
            if section:
                print('%-44s %s' % (title, dict(section.most_common(9))))
            section, title = Counter(), m[1]
if section and '--sections' in sys.argv:
    print('%-44s %s' % (title, dict(section.most_common(9))))
print('total', *('%6d  %s' % (n, k) for k, n in total.most_common(45)), sep='\n')
