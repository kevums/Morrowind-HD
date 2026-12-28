"""Align hardware-log clock (us since system boot) to session-log clock (unix us). usage: hwclock.py <key>"""
import sys, re
from collections import Counter
from common import *

key = sys.argv[1]
KVH = re.compile(r'(\w+)=(\S+)')


def hw(key, name='openmw-ps3-hardware.log'):
    out = []
    for n, line in enumerate(lines(key, name), 1):
        r = dict(KVH.findall(line))
        if 'us' not in r:
            continue
        r['us'] = int(r['us']); r['seq'] = int(r['seq']); r['_line'] = n; r['_raw'] = line
        out.append(r)
    return out


def offset(key):
    s = session(key)
    h = hw(key)
    sess_id = Counter(r['session'] for r in h).most_common()
    hb = [(r['a'], r['us']) for r in s if r.get('event') == 'heartbeat']
    fp = [(int(r['frames']), r['us']) for r in h if r.get('event') == 'frame_presented']
    offs = []
    for frames, hus in fp:
        # interpolate session time for this frame count
        for (f0, u0), (f1, u1) in zip(hb, hb[1:]):
            if f0 <= frames <= f1 and f1 > f0:
                su = u0 + (u1 - u0) * (frames - f0) / (f1 - f0)
                offs.append(su - hus)
                break
    offs.sort()
    return h, s, offs, sess_id


if __name__ == '__main__':
    h, s, offs, sid = offset(key)
    print('hardware sessions:', sid)
    print('hw first', h[0]['seq'], h[0]['us'], h[0].get('event'), 'last', h[-1]['seq'], h[-1]['us'], h[-1].get('event'))
    print('n offsets', len(offs))
    if offs:
        med = offs[len(offs) // 2]
        print('offset us min/med/max', int(offs[0]), int(med), int(offs[-1]), 'spread ms', (offs[-1] - offs[0]) / 1000)
        print('hw boot ->', utcd(h[0]['us'] + med), ' hw last ->', utcd(h[-1]['us'] + med))
    ev = Counter(r.get('event') for r in h)
    print(dict(ev.most_common()))
