"""Survey each pull: session-log rotations, spans, event/phase vocab."""
import sys
from collections import Counter
from common import *

for key in ('534', '532', '531b', '531w', '528', '519'):
    print('=' * 100)
    print(key, PULLS[key])
    for name in ('openmw-ps3-session.log', 'openmw-ps3-session.previous.log', 'openmw-ps3-session.older.log'):
        p = path(key, name)
        if not p.exists():
            print('  missing', name)
            continue
        s = session(key, name)
        if not s:
            print('  empty', name)
            continue
        tags = Counter(r['_tag'] for r in s)
        first, last = s[0], s[-1]
        print(f"  {name}: lines={len(s)} seq {first.get('seq')}..{last.get('seq')} "
              f"{utcd(first['us'])} .. {utcd(last['us'])} dur={(last['us']-first['us'])/1e6:.1f}s tags={dict(tags)} "
              f"last_event={last.get('event')}/{last.get('phase')} lost_last={last.get('lost')}")
        if name == 'openmw-ps3-session.log':
            ev = Counter(r.get('event') for r in s)
            print('   events:', dict(ev.most_common()))
            ph = Counter(r.get('phase') for r in s)
            print('   phases:', dict(ph.most_common()))
    for name in ('openmw-ps3-performance.tsv', 'openmw-ps3-performance.tsv.previous'):
        p = path(key, name)
        if p.exists():
            t = table(key, name)
            if t and 'window_start_us' not in t[0]:
                print(f"  {name}: rows={len(t)} OLD SCHEMA columns={list(t[0].keys())[:12]} first={dict(list(t[0].items())[:8])}")
            elif t:
                print(f"  {name}: rows={len(t)} row {t[0].get('row')}..{t[-1].get('row')} "
                      f"{utcd(t[0]['window_start_us'])} .. {utcd(t[-1]['window_end_us'])} frames={sum(r['frames'] for r in t)}")
                if key == '534' and name.endswith('.tsv'):
                    print('   columns:', list(t[0].keys()))
