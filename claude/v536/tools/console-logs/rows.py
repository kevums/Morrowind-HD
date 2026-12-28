"""Per-row TSV listing with context. usage: rows.py <key> [--from HH:MM:SS] [--to HH:MM:SS]"""
import sys, re
from datetime import datetime, timezone
from common import *

PH = ['input', 'lua_sync', 'mechanics', 'physics', 'world', 'gui', 'lua_start', 'rendering', 'lua_finish']
MARK = {'loading_wallpaper_shown', 'grid_complete', 'scene_clear', 'load_begin', 'save_begin', 'save_committed',
        'return_to_title', 'exit_requested'}


def wp_events(key):
    """(us, text) for interesting wp1159 lines, using the session's date."""
    s = session(key)
    day0 = datetime.fromtimestamp(s[0]['us'] / 1e6, tz=timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
    base = int(day0.timestamp() * 1e6)
    out = []
    prev = None
    try:
        ls = lines(key, 'openmw-wp1159.log')
    except FileNotFoundError:
        return out
    for n, line in enumerate(ls, 1):
        m = re.match(r'^\[(\d\d):(\d\d):(\d\d)\.(\d\d\d) (\w)\] (.*)$', line)
        if not m:
            continue
        hh, mm, ss, ms = map(int, m.groups()[:4])
        us = base + ((hh * 60 + mm) * 60 + ss) * 1000000 + ms * 1000
        if us < s[0]['us'] - 6 * 3600 * 1e6:
            us += 86400 * 1000000
        out.append((us, n, m.group(5), m.group(6)))
    return out


if __name__ == '__main__':
    args = sys.argv[1:]
    key = args[0]
    t0 = t1 = None
    i = 1
    while i < len(args):
        if args[i] == '--from':
            t0 = args[i + 1]; i += 2
        elif args[i] == '--to':
            t1 = args[i + 1]; i += 2
        else:
            i += 1
    t = table(key)
    s = session(key)
    wp = wp_events(key)
    print('row  start        dur_s frames fps   worst  o50 ps | ' + ' '.join(f'{p[:8]:>8}' for p in PH) + ' | wcb markers / wp')
    for r in t:
        a, b = r['window_start_us'], r['window_end_us']
        ts = utc(a)
        if (t0 and ts < t0) or (t1 and ts > t1):
            continue
        marks = [f"{x.get('event')}[{x.get('detail')}]" for x in s if a <= x['us'] < b and x.get('event') in MARK | {'inventory_avatar_open', 'inventory_avatar_closed', 'allocation_failed', 'inventory_update'}]
        wpm = []
        for us, n, lvl, text in wp:
            if a <= us < b:
                mm = re.search(r'MENU_ACTION schema=1 phase=execute action=(\d+)', text)
                if mm:
                    wpm.append('act' + mm.group(1))
                mm = re.search(r'\[WTP\] (BOARD|COAST|CAMERA \w+)', text)
                if mm:
                    wpm.append(mm.group(1))
                if 'Loading cell' in text:
                    wpm.append('cell:' + text.split('Loading cell', 1)[1].strip()[:28])
                if 'Lua error' in text or 'bad_alloc' in text:
                    wpm.append('ERR')
        dur = (b - a) / 1e6
        ps = r['phase_samples']
        vals = ' '.join(f"{r[p] / 1000:8.2f}" for p in PH)
        print(f"{r['row']:3d} {ts} {dur:5.2f} {r['frames']:5d} {r['frames'] / dur:5.1f} {r['worst_frame_us'] / 1000:6.0f} {r['over_50ms']:4d} {ps:2d} | {vals} | {r.get('world_callback_calls')} {','.join(marks)} {' '.join(wpm)}")
