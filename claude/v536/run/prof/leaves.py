"""Own time by function for one sampled thread, all samples (also those whose stack could not be walked).
python -B leaves.py REC LINK THREAD PHASES|- [N]"""
import bisect, collections, re, sys
sys.path.insert(0, '.')
import symbols
rec, link, thread, phases = sys.argv[1:5]
n = int(sys.argv[5]) if len(sys.argv) > 5 else 40
syms = symbols.load(link); st = [s[0] for s in syms]
def fn(a):
    i = bisect.bisect_right(st, a) - 1
    return i if i >= 0 and a < syms[i][0] + syms[i][1] else -1
want = None if phases == '-' else set(phases.split(','))
own = collections.Counter(); lib = collections.Counter(); total = 0
with open(rec) as f:
    next(f)
    for l in f:
        p = l.split()
        if len(p) < 4 or p[1] != thread or (want and p[0].split('@')[0] not in want): continue
        total += 1
        i = fn(int(p[2], 16))
        name = syms[i][2] if i >= 0 else '?'
        own[re.sub(r'\(.*', '', name)[:90] if not name.startswith('(') else name[:90]] += 1
idle = own.pop('pte_osSemaphorePend', 0)
busy = total - idle
print('samples', total, 'busy', busy, '= %.1f%% of wall time' % (100 * busy / total))
for k, v in own.most_common(n): print('%5.1f%% of busy  %s' % (100 * v / busy, k))
