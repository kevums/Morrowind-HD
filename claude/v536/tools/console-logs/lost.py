"""Where does the lost-log counter move, and what is logged around it."""
from common import *

for label, key, name in (('5.34', '534', 'openmw-ps3-session.log'), ('5.32', '532', 'openmw-ps3-session.log'),
                         ('5.31w', '531w', 'openmw-ps3-session.log'), ('5.31b', '532', 'openmw-ps3-session.previous.log'),
                         ('5.28', '528', 'openmw-ps3-session.log'), ('5.19', '519', 'openmw-ps3-session.log')):
    s = session(key, name)
    print('=' * 10, label, 'final lost =', s[-1].get('lost'), ' seq gaps:', [(a['seq'], b['seq']) for a, b in zip(s, s[1:]) if b['seq'] != a['seq'] + 1][:10])
    prev = s[0]
    for r in s[1:]:
        if r.get('lost') != prev.get('lost'):
            print(f"  lost {prev.get('lost')}->{r.get('lost')} between seq {prev['seq']} {utc(prev['us'])} {prev.get('event')}/{prev.get('phase')} K={mib(prev['kernel'])}"
                  f" and seq {r['seq']} {utc(r['us'])} {r.get('event')}/{r.get('phase')} [{r.get('detail')}] a={r.get('a')} K={mib(r['kernel'])}")
        prev = r
