"""Menu spans from hardware move_menu_mode, with the wp1159 action that opened them and memory before/peak/after."""
import sys, re
from hwclock2 import pair_offset
from rows import wp_events
from common import *

key = sys.argv[1]
h, s, gw, fp, offs = pair_offset(key)
so = sorted(offs)
off = so[len(so) // 2]
wp = wp_events(key)
acts = [(us, int(re.search(r'action=(\d+)', t).group(1))) for us, n, lvl, t in wp if 'MENU_ACTION' in t and 'phase=execute' in t]
mm = [(r['us'] + off, r['active']) for r in h if r.get('event') == 'move_menu_mode']
print('offset spread ms', (so[-1] - so[0]) / 1000, 'n menu events', len(mm))
spans = []
cur = None
for us, a in mm:
    if a == '1':
        cur = us
    elif cur is not None:
        spans.append((cur, us)); cur = None
if cur is not None:
    spans.append((cur, None))
mem = [r for r in s if isinstance(r.get('kernel'), int)]
for a, b in spans:
    prior = [x for x in acts if a - 1500000 <= x[0] <= a + 200000 and x[1] in (0, 3, 13, 14, 27, 41, 9)]
    before = [r for r in mem if r['us'] <= a - 100000][-1]
    during = [r for r in mem if a <= r['us'] <= (b or mem[-1]['us'])]
    after = [r for r in mem if b and r['us'] >= b + 300000][:1]
    pk = max(during, key=lambda r: r['used']) if during else None
    mk = min(during, key=lambda r: r['kernel']) if during else None
    lb = [r for r in during if r.get('event') == 'large_buffers']
    print(f"{utc(a)} -> {utc(b) if b else 'END     '} dur={(((b or mem[-1]['us']) - a) / 1e6):6.2f}s act={[x[1] for x in prior]} "
          f"before K={mib(before['kernel']):5.2f} U={mib(before['used']):6.2f} | peakU={mib(pk['used']) if pk else '-'} minK={mib(mk['kernel']) if mk else '-'} "
          f"| after K={mib(after[0]['kernel']) if after else '-'} U={mib(after[0]['used']) if after else '-'} | LBmax={max((mib(r['a']) for r in lb), default='-')}")
