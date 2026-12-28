"""Q4: Watercraft SLOW_FRAME / PS3Hull distributions and ms per cast (5.34)."""
import re, statistics as st
from common import *
from rows import wp_events

KVH = re.compile(r'(\w+)=(\S+)')


def pct(v, p):
    v = sorted(v)
    if not v:
        return float('nan')
    k = (len(v) - 1) * p
    f = int(k)
    c = min(f + 1, len(v) - 1)
    return v[f] + (v[c] - v[f]) * (k - f)


def dist(name, v):
    print(f"  {name:<26} n={len(v):2d} min={min(v):8.2f} p25={pct(v, .25):8.2f} med={st.median(v):8.2f} mean={st.mean(v):8.2f} p75={pct(v, .75):8.2f} max={max(v):8.2f}")


for key in ('534', '532', '531w'):
    wp = wp_events(key)
    t = table(key)
    sf = []
    hull = []
    for us, n, lvl, text in wp:
        if '[Watercraft] SLOW_FRAME' in text:
            f = dict(KVH.findall(text))
            sf.append(dict(us=us, line=n, mode=f['mode'], frame=float(f['frame_ms']), motion=float(f['motion_max_ms']),
                           rays=int(f['rays_max']), status=f['status'], count=int(f['count'])))
        if '[PS3Hull]' in text:
            f = dict(KVH.findall(text))
            hull.append(dict(us=us, line=n, samples=int(f['samples']), rays=int(f['rays']), kib=int(f['lua_kib'])))
    print('=' * 10, key, 'SLOW_FRAME lines', len(sf), 'PS3Hull lines', len(hull))
    if not sf:
        continue
    helm = [x for x in sf if x['mode'] == 'helm']
    rayed = [x for x in sf if x['rays'] > 0]
    helm_rayed = [x for x in helm if x['rays'] > 0]
    noray = [x for x in sf if x['rays'] == 0]
    print(' status counts:', {s: sum(1 for x in sf if x['status'] == s) for s in sorted({x['status'] for x in sf})},
          ' mode counts:', {s: sum(1 for x in sf if x['mode'] == s) for s in sorted({x['mode'] for x in sf})})
    dist('rays_max (all)', [x['rays'] for x in sf])
    if rayed:
        dist('rays_max (rays>0)', [x['rays'] for x in rayed])
        dist('motion_max_ms (rays>0)', [x['motion'] for x in rayed])
        dist('ms per cast (rays>0)', [x['motion'] / x['rays'] for x in rayed])
        dist('us per cast (rays>0)', [1000 * x['motion'] / x['rays'] for x in rayed])
    dist('motion_max_ms (all)', [x['motion'] for x in sf])
    if noray:
        dist('motion_max_ms (rays=0)', [x['motion'] for x in noray])
    dist('frame_ms (all)', [x['frame'] for x in sf])
    print('  frame_ms == 200.0 in', sum(1 for x in sf if x['frame'] >= 200.0), 'of', len(sf))
    dist('count (slow frames/report)', [x['count'] for x in sf])
    print('  sum count =', sum(x['count'] for x in sf))
    if len(rayed) > 2:
        xs = [x['rays'] for x in rayed]
        ys = [x['motion'] for x in rayed]
        mx, my = st.mean(xs), st.mean(ys)
        sxx = sum((a - mx) ** 2 for a in xs)
        sxy = sum((a - mx) * (b - my) for a, b in zip(xs, ys))
        syy = sum((b - my) ** 2 for b in ys)
        slope = sxy / sxx
        icpt = my - slope * mx
        r = sxy / (sxx * syy) ** 0.5
        print(f"  OLS motion_ms = {icpt:.1f} + {slope * 1000:.1f} us/cast * rays   r={r:.3f} n={len(xs)}")
        # through-origin
        print(f"  through-origin slope = {1000 * sum(a * b for a, b in zip(xs, ys)) / sum(a * a for a in xs):.1f} us/cast; total motion/total rays = {1000 * sum(ys) / sum(xs):.1f} us/cast")
    if hull:
        dist('PS3Hull rays', [x['rays'] for x in hull])
        dist('PS3Hull lua_kib', [x['kib'] for x in hull])
        print('  PS3Hull:', [(utc(x['us'])[:8], x['samples'], x['rays'], x['kib']) for x in hull])
        # sample rate
        if len(hull) > 2:
            d = [(b['samples'] - a['samples']) / ((b['us'] - a['us']) / 1e6) for a, b in zip(hull, hull[1:])]
            dist('hull samples per second', d)
    # join with TSV rows
    print('  per report: time mode status rays motion frame count | row fps lua_finish lua_sync lua_start world ms/cast')
    for x in sf:
        row = [r for r in t if r['window_start_us'] <= x['us'] < r['window_end_us']]
        # the report covers the ~5 s before its timestamp: choose the row with most overlap of [us-5s, us]
        best = None
        bo = 0
        for r in t:
            o = min(r['window_end_us'], x['us']) - max(r['window_start_us'], x['us'] - 5000000)
            if o > bo:
                bo, best = o, r
        if best:
            dur = (best['window_end_us'] - best['window_start_us']) / 1e6
            extra = f"{best['row']:3d} {best['frames'] / dur:5.1f} {best['lua_finish'] / 1000:7.2f} {best['lua_sync'] / 1000:6.2f} {best['lua_start'] / 1000:6.2f} {best['world'] / 1000:6.2f}"
        else:
            extra = ''
        mpc = f"{1000 * x['motion'] / x['rays']:6.1f}us" if x['rays'] else '   -'
        print(f"   L{x['line']:<4d} {utc(x['us'])} {x['mode']:5} {x['status']:5} {x['rays']:5d} {x['motion']:7.2f} {x['frame']:6.1f} {x['count']:3d} | {extra} {mpc}")
