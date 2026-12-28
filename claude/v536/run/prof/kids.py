"""Shares of the direct callees of a function, over all its appearances (nearest to the leaf wins).
    python -B kids.py REC LINK PHASES|- FUNCTION_SUBSTRING [--top N] [--outer]   (--outer: the outermost appearance)"""
import bisect
import collections
import sys
from argparse import ArgumentParser
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import symbols

c = ArgumentParser()
c.add_argument('rec'); c.add_argument('link'); c.add_argument('phases'); c.add_argument('want'); c.add_argument('--top', type=int, default=30)
c.add_argument('--outer', action='store_true')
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
want = {i for i, s in enumerate(syms) if a.want in s[2]}
n = hit = 0
kids = collections.Counter()
with open(a.rec, encoding='utf-8', errors='replace') as f:
    next(f)
    for l in f:
        p = l.split()
        if len(p) < 4 or p[1] != '0' or phases and p[0].split('@')[0] not in phases:
            continue
        n += 1
        pc, lr, chain = fn(p[2]), fn(p[3]), [fn(x) for x in p[4:]]
        stack = [pc]
        if lr != pc and lr >= 0 and (not chain or chain[0] != lr):
            stack.append(lr)
        stack += chain
        at = [i for i, x in enumerate(stack) if x in want]
        if not at:
            continue
        hit += 1
        k = at[-1] if a.outer else at[0]
        kids[stack[k - 1] if k else -2] += 1
print(f'{n} samples, {hit} inside = {100 * hit / max(n, 1):.2f} %')
for i, k in kids.most_common(a.top):
    print(f'{100 * k / n:6.2f}%  {"(own code)" if i == -2 else syms[i][2][:140] if i >= 0 else "?"}')
