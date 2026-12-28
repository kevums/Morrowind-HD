"""Heartbeats after each load, with nearest large_buffers live and cell context."""
import sys
from common import *

SESS = [
    ('5.34 both', '534', 'openmw-ps3-session.log'),
    ('5.32 both', '532', 'openmw-ps3-session.log'),
    ('5.31 both (full)', '532', 'openmw-ps3-session.previous.log'),
    ('5.31 watercraft', '531w', 'openmw-ps3-session.log'),
    ('5.28 none', '528', 'openmw-ps3-session.log'),
    ('5.19 none', '519', 'openmw-ps3-session.log'),
]
N = int(sys.argv[1]) if len(sys.argv) > 1 else 5
for label, key, name in SESS:
    s = session(key, name)
    print('=' * 20, label)
    loads = [r for r in s if r.get('event') == 'load_begin']
    for lb in loads:
        print(f" load_begin seq={lb['seq']} {utc(lb['us'])}")
        n = 0
        lastlb = None
        grid = None
        for r in s:
            if r['us'] <= lb['us']:
                continue
            ev = r.get('event')
            if ev == 'large_buffers':
                lastlb = r
            if ev == 'grid_complete':
                grid = r.get('detail')
            if ev == 'load_begin':
                break
            if ev == 'heartbeat':
                n += 1
                print(f"   hb seq={r['seq']:<5d} {utc(r['us'])} frame={r['a']:<6d} K={mib(r['kernel']):6.2f} A={mib(r['arena']):6.2f} U={mib(r['used']):6.2f} "
                      f"LB={mib(lastlb['a']) if lastlb else '-'} grid={grid}")
                if n >= N:
                    break
