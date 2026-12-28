"""Q3/Q4 aggregates over explicit TSV row sets."""
import statistics as st
from common import *

PH = ['input', 'lua_sync', 'lua_start', 'lua_finish', 'mechanics', 'physics', 'world', 'gui', 'rendering']
ALL = 'prelude input sound lua_sync state scripts mechanics gameplay_input physics world tes3mp gui resources events update tracked_hands focus lua_start rendering lua_finish'.split()
MARK = {'loading_wallpaper_shown', 'grid_complete', 'scene_clear', 'load_begin', 'save_begin', 'save_committed',
        'return_to_title', 'exit_requested'}


def rng(*parts):
    out = []
    for p in parts:
        if isinstance(p, tuple):
            out.extend(range(p[0], p[1] + 1))
        else:
            out.append(p)
    return out


def agg(rows):
    frames = sum(r['frames'] for r in rows)
    secs = sum(r['window_end_us'] - r['window_start_us'] for r in rows) / 1e6
    ps = sum(r['phase_samples'] for r in rows)
    out = dict(n=len(rows), secs=secs, frames=frames, fps=frames / secs,
               med=st.median(r['frames'] / ((r['window_end_us'] - r['window_start_us']) / 1e6) for r in rows),
               lo=min(r['frames'] / ((r['window_end_us'] - r['window_start_us']) / 1e6) for r in rows),
               hi=max(r['frames'] / ((r['window_end_us'] - r['window_start_us']) / 1e6) for r in rows),
               o50=100.0 * sum(r['over_50ms'] for r in rows) / frames, ps=ps,
               worst=max(r['worst_frame_us'] for r in rows) / 1000)
    for p in ALL:
        out[p] = sum(r[p] * r['phase_samples'] for r in rows) / ps / 1000
    out['sum_all'] = sum(out[p] for p in ALL)
    return out


def show(label, key, rowids, t=None):
    t = t or table(key)
    byrow = {r['row']: r for r in t}
    rows = [byrow[i] for i in rowids]
    a = agg(rows)
    print(f"{label:<44} rows={a['n']:3d} {utc(rows[0]['window_start_us'])[:8]}-{utc(rows[-1]['window_end_us'])[:8]} s={a['secs']:6.1f} fr={a['frames']:5d} "
          f"fps={a['fps']:5.2f} med={a['med']:5.2f} [{a['lo']:.1f}-{a['hi']:.1f}] o50={a['o50']:4.1f}% ps={a['ps']:3d} | "
          + ' '.join(f"{p}={a[p]:.2f}" for p in PH) + f" | sum20={a['sum_all']:.1f} worst={a['worst']:.0f}")
    return a


if __name__ == '__main__':
    print('--- Set A: Wolverine Hall exterior cell (18,3), walking')
    show('5.28 none  A(18,3)', '528', rng((16, 25)))
    show('5.31 watercraft A(18,3)', '531w', rng((16, 23)))
    show('5.32 both  A(18,3)', '532', rng((14, 21)))
    show('5.34 both  A(18,3)', '534', rng((10, 21)))
    print('--- Set B: Sadrith Mora dock cell (17,4), walking (rows >=5 s after arrival)')
    show('5.19 none  B(17,4) load1 early (2-3,5-9)', '519', rng(2, 3, (5, 9)))
    show('5.19 none  B(17,4) load1 late (10,13-18)', '519', rng(10, (13, 18)))
    show('5.19 none  B(17,4) load3 (71-78)', '519', rng((71, 78)))
    show('5.19 none  B(17,4) all', '519', rng(2, 3, (5, 10), (13, 18), (71, 78)))
    show('5.28 none  B(17,4) load2 (11-14)', '528', rng((11, 14)))
    show('5.28 none  B(17,4) load3 (38-45)', '528', rng((38, 45)))
    show('5.28 none  B(17,4) all', '528', rng((11, 14), (38, 45)))
    show('5.31 watercraft B(17,4) (30-36)', '531w', rng((30, 36)))
    show('5.31 watercraft B(17,4) (32-36)', '531w', rng((32, 36)))
    show('5.32 both  B(17,4) (24-29)', '532', rng((24, 29)))
    show('5.34 both  B(17,4) (25-29)', '534', rng((25, 29)))
    print('--- Set C: Balmora exterior, walking')
    show('5.19 none  C Balmora (-3,-2) (27-28,36-40)', '519', rng(27, 28, (36, 40)))
    show('5.19 none  C Balmora west (42-63)', '519', rng((42, 63)))
    show('5.28 none  C Balmora (2-4)', '528', rng((2, 4)))
    show('5.31 both  C Balmora (36-39,41,45,47-55,57)', '531b', rng((36, 39), 41, 45, (47, 55), 57))
    show('5.31 both  Seyda Neen (63-66,68-71,73-83)', '531b', rng((63, 66), (68, 71), (73, 83)))
    show('5.31 both  Suran (86-87,89-97)', '531b', rng(86, 87, (89, 97)))
    print('--- Interiors right after load (Ald-ruhn Guild of Mages)')
    show('5.31 watercraft guild (3-5)', '531w', rng((3, 5)))
    show('5.32 both guild (2-6)', '532', rng((2, 6)))
    show('5.34 both guild (1-2)', '534', rng(1, 2))
    print('--- Menus')
    show('5.28 none vanilla inventory open idle (48-50)', '528', rng((48, 50)))
    show('5.31 both IER open idle (102-129)', '531b', rng((102, 129)))
    show('5.31 both IER in use, guild (5-12,15-17)', '531b', rng((5, 12), (15, 17)))
    show('5.34 both IER open at helm (67)', '534', [67])
    show('5.34 both IER open coast (65)', '534', [65])
    print('--- 5.28 proxy filter (analyze.py) whole run')
    t = table('528')
    s = session('528')
    markers = [r['us'] for r in s if r.get('event') in MARK]
    proxy = [r['row'] for r in t if 5000000 <= r['window_end_us'] - r['window_start_us'] <= 6000000
             and not any(r['window_start_us'] <= m < r['window_end_us'] for m in markers)
             and r['world_callback_calls'] == 1 and all(r[k] for k in ('world', 'physics', 'phase_samples', 'render_samples'))]
    show(f'5.28 none proxy rows n={len(proxy)}', '528', proxy, t)
    for key, lab in (('519', '5.19 none'), ('531b', '5.31 both'), ('531w', '5.31 watercraft'), ('532', '5.32 both'), ('534', '5.34 both')):
        t = table(key)
        s = session(key)
        markers = [r['us'] for r in s if r.get('event') in MARK]
        proxy = [r['row'] for r in t if 5000000 <= r['window_end_us'] - r['window_start_us'] <= 6000000
                 and not any(r['window_start_us'] <= m < r['window_end_us'] for m in markers)
                 and r['world_callback_calls'] >= 1 and all(r[k] for k in ('world', 'physics', 'phase_samples', 'render_samples'))]
        show(f'{lab} proxy(wcb>=1) n={len(proxy)}', key, proxy, t)
    print('--- Q4: 5.34 piloting')
    show('5.34 HELD all (31,35-43,46-62)', '534', rng(31, (35, 43), (46, 62)))
    show('5.34 HELD epoch5 (35-43)', '534', rng((35, 43)))
    show('5.34 HELD epoch5 no-menu (35,37-43)', '534', rng(35, (37, 43)))
    show('5.34 HELD epoch7 (46-62)', '534', rng((46, 62)))
    show('5.34 HELD epoch7 no-journal (46-47,49-62)', '534', rng(46, 47, (49, 62)))
    show('5.34 HELD epoch7 fast (48-50)', '534', rng((48, 50)))
    show('5.34 HELD epoch7 slow (51-56)', '534', rng((51, 56)))
    show('5.34 COAST (44)', '534', [44])
    show('5.34 COAST epoch8 (64-65) menus', '534', rng(64, 65))
    show('5.34 on foot dock (25-29)', '534', rng((25, 29)))
    print('--- Q4: 5.32 and 5.31w piloting')
    show('5.32 HELD (31-32)', '532', rng(31, 32))
    show('5.31w HELD (38-40)', '531w', rng((38, 40)))
