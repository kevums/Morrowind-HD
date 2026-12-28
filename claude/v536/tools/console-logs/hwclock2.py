"""Pair gpu_work (session) with frame_presented (hardware) in order. usage: hwclock2.py <key>"""
import sys
from hwclock import hw
from common import *


def pair_offset(key):
    s = session(key)
    h = hw(key)
    gw = [r for r in s if r.get('event') == 'gpu_work']
    fp = [r for r in h if r.get('event') == 'frame_presented']
    n = min(len(gw), len(fp))
    # align from the end (hardware may have rotated)
    offs = [g['us'] - f['us'] for g, f in zip(gw[-n:], fp[-n:])]
    return h, s, gw, fp, offs


if __name__ == '__main__':
    key = sys.argv[1]
    h, s, gw, fp, offs = pair_offset(key)
    print('gpu_work', len(gw), 'frame_presented', len(fp))
    so = sorted(offs)
    print('offset min/med/max', so[0], so[len(so) // 2], so[-1], 'spread ms', (so[-1] - so[0]) / 1000)
    for g, f, o in list(zip(gw[-len(offs):], fp[-len(offs):], offs))[-8:]:
        print(utc(g['us']), 'draws', g['a'], '| hw us', f['us'], 'frames', f['frames'], 'off', o)
    med = so[len(so) // 2]
    print('hw boot ->', utcd(h[0]['us'] + med), ' hw last ->', utcd(h[-1]['us'] + med), ' (using median)')
    print('hw last using min/max:', utcd(h[-1]['us'] + so[0]), utcd(h[-1]['us'] + so[-1]))
