"""Event vocabulary with detail strings and an example, across pulls."""
from collections import OrderedDict, Counter
from common import *

seen = OrderedDict()
ndet = Counter()
dets = {}
for key in ('534', '532', '531b', '531w', '528', '519'):
    for r in session(key):
        k = r.get('event')
        dets.setdefault(k, set()).add(r.get('detail'))
        if k not in seen:
            seen[k] = (key, r)
for ev, (key, r) in seen.items():
    d = sorted(x or '' for x in dets[ev])
    extra = '' if len(d) == 1 else f" (+{len(d)-1} other details e.g. {d[:3]})"
    print(f"{ev:<34} [{key}] ph={r.get('phase'):<22} detail={r.get('detail')!s:.90}  a={r.get('a')} b={r.get('b')} c={r.get('c')} d={r.get('d')}{extra:.200}")
