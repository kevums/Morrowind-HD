"""Budget timeline: kernel + slab arena + large buffers, with gpu/native cache columns.
usage: budget.py <key> [name] [--from HH:MM:SS] [--to HH:MM:SS] [--every N]"""
import sys
from common import *

args = sys.argv[1:]
key = args[0]
name = 'openmw-ps3-session.log'
t0 = t1 = None
every = 1
i = 1
while i < len(args):
    if args[i] == '--from':
        t0 = args[i + 1]; i += 2
    elif args[i] == '--to':
        t1 = args[i + 1]; i += 2
    elif args[i] == '--every':
        every = int(args[i + 1]); i += 2
    else:
        name = args[i]; i += 1
s = session(key, name)
last = {}
n = 0
print('seq   utc           K      arena  used   slack  LBlive LBidle  sum    | natGeo natTex nG  nT  | gpuGeoLive gpuTexLive | hb_frame')
for r in s:
    ev = r.get('event')
    if ev == 'native_cache':
        last['nc'] = r
    elif ev == 'gpu_bytes':
        last['gb'] = r
    elif ev == 'heartbeat':
        last['hb'] = r
    elif ev == 'large_buffers':
        t = utc(r['us'])
        if (t0 and t < t0) or (t1 and t > t1):
            continue
        n += 1
        if n % every:
            continue
        nc, gb, hb = last.get('nc'), last.get('gb'), last.get('hb')
        tot = r['kernel'] + r['arena'] + r['a'] + r['b']
        print(f"{r['seq']:5d} {t} {mib(r['kernel']):6.2f} {mib(r['arena']):6.2f} {mib(r['used']):6.2f} {mib(r['arena']-r['used']):5.2f} "
              f"{mib(r['a']):6.2f} {mib(r['b']):5.2f} {mib(tot):7.2f} | "
              + (f"{mib(nc['a']):5.2f} {mib(nc['b']):6.2f} {nc['c']:3d} {nc['d']:3d}" if nc else ' ' * 22) + ' | '
              + (f"{mib(gb['c']):6.2f} {mib(gb['d']):6.2f}" if gb else ' ' * 13) + ' | '
              + (f"{hb['a']}" if hb else '') + f" allocs={r['c']} reuses={r['d']} ph={r.get('phase')}")
