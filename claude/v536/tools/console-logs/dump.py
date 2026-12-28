"""Compact dump of a session log. usage: dump.py <pullkey> [name] [--skip ev1,ev2] [--only ev1,ev2] [--from seq] [--to seq]"""
import sys
from common import *

args = sys.argv[1:]
key = args[0]
name = 'openmw-ps3-session.log'
skip, only = set(), set()
lo, hi = 0, 10**9
i = 1
while i < len(args):
    a = args[i]
    if a == '--skip':
        skip = set(args[i + 1].split(',')); i += 2
    elif a == '--only':
        only = set(args[i + 1].split(',')); i += 2
    elif a == '--from':
        lo = int(args[i + 1]); i += 2
    elif a == '--to':
        hi = int(args[i + 1]); i += 2
    else:
        name = a; i += 1
s = session(key, name)
for r in s:
    if not (lo <= r['seq'] <= hi):
        continue
    ev = r.get('event')
    if ev in skip or (only and ev not in only):
        continue
    print(f"{r['seq']:5d} {utc(r['us'])} {ev:<32.32} {r.get('phase',''):<26.26} K={mib(r['kernel']):7.2f} A={mib(r['arena']):7.2f} U={mib(r['used']):7.2f} F={mib(r['free']):6.2f} "
          f"bl={r.get('blocks')} a={r.get('a')} b={r.get('b')} c={r.get('c')} d={r.get('d')} lost={r.get('lost')} | {r.get('detail','')}")
