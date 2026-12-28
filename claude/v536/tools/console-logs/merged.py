"""Merged timeline across session log, wp1159 log and hardware log.
usage: merged.py <key> <HH:MM:SS.mmm from> <HH:MM:SS.mmm to> [--nohw ev1,ev2] [--width N]"""
import sys, re
from datetime import datetime, timezone
from hwclock2 import pair_offset
from common import *

key, t0, t1 = sys.argv[1:4]
skip_hw = set()
width = 300
args = sys.argv[4:]
i = 0
while i < len(args):
    if args[i] == '--nohw':
        skip_hw = set(args[i + 1].split(',')); i += 2
    elif args[i] == '--width':
        width = int(args[i + 1]); i += 2
    else:
        i += 1
h, s, gw, fp, offs = pair_offset(key)
so = sorted(offs)
# tail offset: median of the last 12 pairs
tail = sorted(offs[-12:])
off = tail[len(tail) // 2]
day = datetime.fromtimestamp(s[0]['us'] / 1e6, tz=timezone.utc).strftime('%Y-%m-%d')
rows = []
for r in s:
    t = utc(r['us'])
    rows.append((r['us'], 'S', f"seq={r['seq']} {r.get('event')} ph={r.get('phase')} [{r.get('detail')}] K={mib(r['kernel'])} A={mib(r['arena'])} U={mib(r['used'])} a={r.get('a')} b={r.get('b')} c={r.get('c')} d={r.get('d')} lost={r.get('lost')}"))
for r in h:
    if r.get('event') in skip_hw:
        continue
    raw = r['_raw']
    raw = re.sub(r'^OPENMW_PS3_HW schema=1 build=\S+ session=\d+ ', '', raw)
    rows.append((r['us'] + off, 'H', raw))
date0 = datetime.strptime(day, '%Y-%m-%d').replace(tzinfo=timezone.utc)
for n, line in enumerate(lines(key, 'openmw-wp1159.log'), 1):
    m = re.match(r'^\[(\d\d):(\d\d):(\d\d)\.(\d\d\d) (\w)\] (.*)$', line)
    if not m:
        continue
    hh, mm, ss, ms = map(int, m.groups()[:4])
    us = int(date0.timestamp() * 1e6) + ((hh * 60 + mm) * 60 + ss) * 1000000 + ms * 1000
    # handle sessions crossing midnight relative to day of first session event
    if us < s[0]['us'] - 43200 * 1e6:
        us += 86400 * 1000000
    rows.append((us, 'W', f"L{n} [{m.group(5)}] {m.group(6)}"))
rows.sort(key=lambda x: x[0])
print('hardware->session offset used (us):', off, ' day', day)
for us, src, text in rows:
    t = utc(us)
    if t0 <= t <= t1:
        print(f"{t} {src} {text[:width]}")
