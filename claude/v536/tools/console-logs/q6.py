"""Q6: Lua errors / exceptions in wp1159 logs, grouped by normalised message."""
import re
from collections import Counter, OrderedDict
from common import *

PAT = re.compile(r'Lua error|stack traceback|\[string|bad_alloc|Error in |failed\.|Exception|exception|Fatal|FATAL|\[E\]')
for key in ('534', '532', '531b', '531w'):
    ls = lines(key, 'openmw-wp1159.log')
    print('=' * 12, key, PULLS[key], 'lines', len(ls))
    lvl = Counter()
    for l in ls:
        m = re.match(r'^\[[\d:.]+ (\w)\]', l)
        if m:
            lvl[m.group(1)] += 1
    print(' level counts:', dict(lvl))
    pats = OrderedDict([('L@0x', r'L@0x'), ('L0x (local script)', r'\bL0x'), ('Lua error', r'Lua error'), ('[string', r'\[string'),
                        ('stack traceback', r'stack traceback'), ('std::bad_alloc', r'std::bad_alloc'),
                        ('Error in DelayedAction', r'Error in DelayedAction'), ('[E] lines', r'^\[[\d:.]+ E\]')])
    for name, p in pats.items():
        hits = [l for l in ls if re.search(p, l)]
        print(f"  pattern {name:<24} {len(hits)}")
    groups = OrderedDict()
    for n, l in enumerate(ls, 1):
        if not PAT.search(l):
            continue
        if re.search(r'^\[[\d:.]+ [IW]\]', l) and not re.search(r'Lua error|bad_alloc|\[string|traceback', l):
            continue
        body = re.sub(r'^\[[\d:.]+ \w\] ', '', l)
        norm = re.sub(r'0x[0-9a-fA-F]+', '0x#', body)
        norm = re.sub(r'\d+\.\d+', '#.#', norm)
        norm = norm[:230]
        g = groups.setdefault(norm, dict(n=0, first=None, last=None, example=None, line=None))
        g['n'] += 1
        t = re.match(r'^\[([\d:.]+)', l).group(1) if l.startswith('[') else '?'
        if g['first'] is None:
            g['first'] = t; g['example'] = l[:420]; g['line'] = n
        g['last'] = t
    for norm, g in groups.items():
        print(f"  x{g['n']:<3d} {g['first']}..{g['last']} L{g['line']}: {g['example']}")
    # traceback context: lines following a Lua error
    idx = [i for i, l in enumerate(ls) if 'Lua error' in l]
    if idx:
        i = idx[0]
        print('  --- first Lua error with following 6 lines:')
        for l in ls[i:i + 7]:
            print('     ', l[:300])
