"""Q1 exact rows per session: title, load, minimum kernel, max arena/used, last sample."""
import sys
from common import *

SESS = [
    ('5.34 both', '534', 'openmw-ps3-session.log'),
    ('5.32 both', '532', 'openmw-ps3-session.log'),
    ('5.31 both (full)', '532', 'openmw-ps3-session.previous.log'),
    ('5.31 both (001315Z pull)', '531b', 'openmw-ps3-session.log'),
    ('5.31 watercraft', '531w', 'openmw-ps3-session.log'),
    ('5.28 none', '528', 'openmw-ps3-session.log'),
    ('5.19 none', '519', 'openmw-ps3-session.log'),
]


def fmt(r):
    return (f"seq={r['seq']:<5d} L{r['_line']:<5d} {utc(r['us'])} K={mib(r['kernel']):6.2f} A={mib(r['arena']):6.2f} "
            f"U={mib(r['used']):6.2f} lost={r.get('lost')} {r.get('event')}/{r.get('phase')} [{str(r.get('detail'))[:40]}] a={r.get('a')}")


for label, key, name in SESS:
    s = [r for r in session(key, name) if 'kernel' in r and isinstance(r.get('kernel'), int)]
    print('=' * 20, label, PULLS[key], name, 'rows', len(s))
    print(' first      ', fmt(s[0]))
    for r in s:
        if r.get('event') == 'title_first_frame' and r.get('detail') == 'push_main_menu':
            print(' title      ', fmt(r))
    loads = [r for r in s if r.get('event') == 'load_begin']
    for r in loads:
        print(' load_begin ', fmt(r))
    for r in s:
        if r.get('event') == 'load_record':
            print('   load_rec ', fmt(r))
    # first heartbeat after each load
    for lb in loads:
        hb = [r for r in s if r.get('event') == 'heartbeat' and r['us'] > lb['us']]
        pr = [r for r in s if r.get('event') == 'load_record' and r.get('detail') == 'player_rendered' and r['us'] > lb['us']]
        if pr:
            hb2 = [r for r in hb if r['us'] > pr[0]['us']]
            if hb2:
                print(' hb1 after  ', fmt(hb2[0]))
                if len(hb2) > 1:
                    print(' hb2 after  ', fmt(hb2[1]))
                if len(hb2) > 2:
                    print(' hb3 after  ', fmt(hb2[2]))
    # minimum kernel after first load
    post = [r for r in s if loads and r['us'] > loads[0]['us']] or s
    mn = min(post, key=lambda r: r['kernel'])
    print(' MIN kernel ', fmt(mn))
    print(' MAX arena  ', fmt(max(s, key=lambda r: r['arena'])))
    print(' MAX used   ', fmt(max(s, key=lambda r: r['used'])))
    print(' last       ', fmt(s[-1]))
    last_hb = [r for r in s if r.get('event') == 'heartbeat']
    if last_hb:
        print(' last hb    ', fmt(last_hb[-1]))
    for ev in ('allocation_failed', 'operator_new_failed', 'allocation_last_resort', 'allocation_recovered'):
        rows = [r for r in s if r.get('event') == ev]
        if rows:
            print(f"  {ev}: n={len(rows)} first {utc(rows[0]['us'])} seq {rows[0]['seq']} last {utc(rows[-1]['us'])} seq {rows[-1]['seq']} sizes={[r.get('a') for r in rows][:14]}")
