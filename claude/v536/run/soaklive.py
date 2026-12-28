"""A soak that is still running: memory at every report mark, faults, exceptions, refused draws. python -B claude/v536/run/soaklive.py NAME"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import aim
import go
import rides

name = sys.argv[1]
session = (go.OUT / (name + '-session-full.log'))
if not session.is_file():
    session = go.OUT / name / 'session-full.log'
beats = [(int(m[1]) / 1e6, *(int(x) / 1048576 for x in m.groups()[1:])) for m in re.finditer(
    r'us=(\d+) event=heartbeat .*?kernel=(\d+) arena=(\d+) used=(\d+) free=(\d+)', session.read_bytes().decode('utf-8', 'replace'))]
with aim.shared(go.solo.HDD.parent / 'log/TTY.log') as f:
    text = f.read().replace(b'\0', b'').decode('utf-8', 'replace')
marks = re.findall(r'\[(\d+):(\d+):([\d.]+) \w\][^\n]*\[P536\] FRAMES label=(\w+) fps=([\d.]+) over50=(\d+) lua_kib=(\d+)', text)
print(len(marks), 'marks,', len(beats), 'heartbeats, kernel first %.2f least %.2f last %.2f' % (beats[0][1], min(b[1] for b in beats), beats[-1][1]))
last = 0
for h, m, s, label, fps, over, lua in marks:
    at = int(h) * 3600 + int(m) * 60 + float(s)
    near = min(beats, key=lambda b: abs(b[0] % 86400 - at))
    between = [b[1] for b in beats if last < b[0] % 86400 <= at] or [near[1]]
    print('%-8s %02d:%02d fps %6s over50 %4s lua %6.2f kernel %6.2f least %6.2f arena %6.2f used %6.2f' % (
        label, int(h), int(m), fps, over, int(lua) / 1024, near[1], min(between), near[2], near[3]))
    last = at
bad = [line[:200] for line in text.split('\n') if rides.BAD.search(line) and 'glDisablei' not in line]
print('problems', len(bad), *bad[:5], sep='\n  ')
print('FAIL lines', re.findall(r'\[P536\] FAIL[^\n]*', text)[:3], 'last step', re.findall(r'\[P536\] STEP (\d+ \w+)', text)[-1:])
