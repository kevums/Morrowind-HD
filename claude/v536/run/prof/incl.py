"""Inclusive shares of the main thread's functions in given phases.
    python -B incl.py REC LINK PHASES|- [REGEX of names] [--top N] [--under SUBSTRING] [--not SUBSTRING,...] [--thread main|worker]
A function counts once per sample, wherever it stands in the stack. --under: only samples with that function in the stack."""
import bisect
import collections
import re
import sys
from argparse import ArgumentParser
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import symbols

c = ArgumentParser()
c.add_argument('rec'); c.add_argument('link'); c.add_argument('phases'); c.add_argument('regex', nargs='?', default='.')
c.add_argument('--top', type=int, default=40); c.add_argument('--under', default=''); c.add_argument('--not', dest='without', default='')
c.add_argument('--thread', default='main')
a = c.parse_args()
syms = symbols.load(a.link)
st = [s[0] for s in syms]
cache = {}


def fn(x):
    i = cache.get(x)
    if i is None:
        v = int(x, 16)
        i = bisect.bisect_right(st, v) - 1
        i = cache[x] = i if i >= 0 and v < syms[i][0] + syms[i][1] else -1
    return i


phases = None if a.phases == '-' else set(a.phases.split(','))
root = 'OMW::Engine::' if a.thread == 'main' else 'MWLua::LuaManager::update('
roots = {i for i, s in enumerate(syms) if s[2].startswith(root)}
lines = []
votes = collections.Counter()
with open(a.rec, encoding='utf-8', errors='replace') as f:
    next(f)
    for l in f:
        p = l.split()
        if len(p) < 4:
            continue
        s = {fn(x) for x in p[4:]}
        if s & roots:
            votes[p[1]] += 1
        if phases and p[0].split('@')[0] not in phases:
            continue
        lines.append((p[1], fn(p[2]), fn(p[3]), [fn(x) for x in p[4:]]))
best = votes.most_common(1)[0][0]
want = re.compile(a.regex)
under = {i for i, s in enumerate(syms) if a.under and a.under in s[2]}
without = {i for i, s in enumerate(syms) if a.without and any(e in s[2] for e in a.without.split(','))}
n = kept = 0
inc = collections.Counter(); own = collections.Counter()
for t, pc, lr, chain in lines:
    if t != best:
        continue
    n += 1
    stack = {pc, lr, *chain}
    if under and not stack & under or without and stack & without:
        continue
    kept += 1
    own[pc] += 1
    for i in stack:
        inc[i] += 1
print(f'{n} samples of thread {best}, {kept} counted ({100 * kept / max(n, 1):.1f} %)')
shown = 0
for i, k in inc.most_common():
    name = syms[i][2] if i >= 0 else '?'
    if not want.search(name):
        continue
    print(f'{100 * k / n:6.2f}% {100 * own[i] / n:6.2f}%  {name[:150]}')
    shown += 1
    if shown >= a.top:
        break
