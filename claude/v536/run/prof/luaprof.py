"""Which script functions and lines take the time, from sampler.py's second file.

python -B luaprof.py REC.samples LINK [--thread 0|1] [--phase a,b] [--top N] [--scripts FOLDER]... [--lines FILE:LINE] [--callers FILE:LINE]
Percentages are of all samples of that thread in these phases (wall time), so they add up with share.py's.
--scripts: folders holding the scripts as they ran; prints the first line of each function. --lines: that function by line,
its callees included.
"""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
cli = ArgumentParser()
cli.add_argument('rec', type=Path)
cli.add_argument('--thread', default='1')
cli.add_argument('--phase', default='')
cli.add_argument('--top', type=int, default=45)
cli.add_argument('--scripts', type=Path, action='append', default=[])
cli.add_argument('--lines')
cli.add_argument('--callers')
a = cli.parse_args()
want = set(a.phase.split(',')) if a.phase else None
total = Counter()
with a.rec.open() as f:
    next(f)
    for l in f:
        p = l.split(' ', 2)
        if p[1] == a.thread and (not want or p[0].split('@')[0] in want):
            total['n'] += 1
functions, samples, damaged = {}, [], 0
with Path(str(a.rec) + '.lua').open(encoding='utf-8') as f:
    for l in f:
        p = l.split()
        if len(p) < 4 or '\0' in l:   # read while the script changed it
            damaged += 1
            continue
        if p[0] == 'F':
            functions[int(p[1])] = (p[3].lstrip('@') if len(p) > 3 else '?', int(p[2]))
        elif p[2] == a.thread and (not want or p[1].split('@')[0] in want):
            try:
                samples.append([tuple(map(int, x.split(':'))) for x in p[4:]])
            except ValueError:
                damaged += 1
n = total['n']
for s in samples:                       # functions whose own line was damaged
    for f, _ in s:
        functions.setdefault(f, ('?', 0))
text = {}


def source(name):
    if name not in text:
        text[name] = []
        tail = name.lower().split('scripts/')[-1]
        for folder in a.scripts:
            for path in folder.rglob('*.lua'):
                if path.as_posix().lower().endswith('/' + tail):
                    text[name] = path.read_text(encoding='utf-8', errors='replace').splitlines()
                    break
    return text[name]


def show(name, line):
    lines = source(name)
    return lines[line - 1].strip()[:110] if 0 < line <= len(lines) else ''


print('samples %d, in scripts %d = %.1f%%, damaged lines left out %d' % (n, len(samples), 100 * len(samples) / max(n, 1), damaged))
if a.lines or a.callers:
    name, first = (a.lines or a.callers).rsplit(':', 1)
    ids = {i for i, (s, l) in functions.items() if s.lower().endswith(name.lower()) and l == int(first)}
    rows, under = Counter(), Counter()
    for s in samples:
        for i, (f, line) in enumerate(s):
            if f in ids:
                rows[line] += 1
                if a.callers and i + 1 < len(s):
                    under['%s:%d' % (functions[s[i + 1][0]][0].split('/')[-1], s[i + 1][1])] += 1
                break
    print('%s: %.2f%%' % (a.lines or a.callers, 100 * sum(rows.values()) / n))
    if a.callers:
        for k, v in under.most_common(25):
            print('%6.2f%%  %s' % (100 * v / n, k))
    else:
        full = next(functions[i][0] for i in ids)
        for line, v in sorted(rows.items()):
            if 100 * v / n >= .02:
                print('%6.2f%% %5d  %s' % (100 * v / n, line, show(full, line)))
    raise SystemExit
own, whole, files = Counter(), Counter(), Counter()
for s in samples:
    if not s:
        continue
    own[s[0][0]] += 1
    for f in {f for f, _ in s}:
        whole[f] += 1
    for f in {functions[f][0] for f, _ in s}:
        files[f] += 1
print('\nby script, callees included')
for k, v in files.most_common(24):
    print('%6.2f%%  %s' % (100 * v / n, k))
print('\nby function:  all    own')
for f, v in whole.most_common(a.top):
    s, l = functions[f]
    print('%11.2f%% %6.2f%%  %s:%d  %s' % (100 * v / n, 100 * own[f] / n, s.split('scripts/')[-1], l, show(s, l)))
