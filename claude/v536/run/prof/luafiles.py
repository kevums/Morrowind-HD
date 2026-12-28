"""Files loaded in a census, with how many copies of their functions live: python -B luafiles.py FILE.heap > list
One line per file: live bytes, most copies of one function, different functions alive, name."""
import sys
from collections import Counter, defaultdict
from luaheap import *
sys.stdout.reconfigure(encoding='utf-8')
h = Heap(sys.argv[1]); o = h.objects
files = defaultdict(lambda: [0, Counter()])
for p in h.live:
    r = o[p]
    if r[0] == PROTO:
        n = h.text(r[2][2]).split('\n')[0].strip('@')
        files[n][0] += r[1]
        files[n][1][(r[3][0], r[3][1], r[3][2])] += 1
for n, (b, c) in sorted(files.items()):
    print(b, max(c.values()), len(c), n)
