"""Where inside one function the samples of a thread fall: python -B inside.py REC LINK THREAD PHASES|- NAME [BYTES]
Prints the share per bucket of BYTES (default 32) with the function's own offsets."""
import bisect, collections, sys
sys.path.insert(0, '.')
import symbols
rec, link, thread, phases, name = sys.argv[1:6]
size = int(sys.argv[6]) if len(sys.argv) > 6 else 32
syms = symbols.load(link)
found = [s for s in syms if name in s[2]]
for s in found: print('%x +%x %s' % (s[0], s[1], s[2][:140]))
want = None if phases == '-' else set(phases.split(','))
hits = collections.Counter(); total = 0
with open(rec) as f:
    next(f)
    for l in f:
        p = l.split()
        if len(p) < 4 or p[1] != thread or (want and p[0].split('@')[0] not in want): continue
        a = int(p[2], 16)
        for s in found:
            if s[0] <= a < s[0] + s[1]:
                hits[(s[0], (a - s[0]) // size)] += 1; total += 1
for (base, k), v in sorted(hits.items()): print('%x +%04x %5.1f%% %s' % (base, k * size, 100 * v / total, '#' * int(60 * v / total)))
print('samples', total)
