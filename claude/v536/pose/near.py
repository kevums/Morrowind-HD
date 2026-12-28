"""People drawn from storage, window by window (256 frames), from a sweep file, with the test's own steps beside them.

    python -B claude/v536/pose/near.py [NAME of a finished run | live | path of a sweep file]
"""
import json, re, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]
LIVE = ROOT / 'openmw-ps3/reports/runtime/wp1711-v391-simulated-move-6411/portable/dev_hdd0/tmp/openmw-claude-sweep.txt'
KEYS = ('flat_near_x10 flat_distant_x10 pose_near_x10 pose_groups_x10 pose_meshes_x10 pose_refused_x10 pose_expired_x10 '
        'skin_recorded_per_frame skin_followers_x10 skin_followers_skipped_x10 skin_followers_pose_blocked_x10 held_x10 '
        'rebuilds flat_near_us flat_osg_us actor_cull_us_per_frame').split()
what = sys.argv[1] if len(sys.argv) > 1 else 'live'
path = LIVE if what == 'live' else Path(what) if Path(what).is_file() else ROOT / 'claude/v536/run/out' / what / 'openmw-claude-sweep.txt'
print('%6s ' % 'frame' + ' '.join('%10s' % k.replace('_per_frame', '').replace('_x10', '').replace('skin_followers', 'foll')[-10:] for k in KEYS))
for line in path.read_text(errors='replace').splitlines():
    if 'ACTOR_CULL ' in line:
        d = dict(re.findall(r'(\w+)=(-?\d+)', line))
        print('%6s ' % d['frame'] + ' '.join('%10s' % (d.get(k, '-') if not k.endswith('x10') else '%.1f' % (int(d.get(k, 0)) / 10)) for k in KEYS))
    elif 'NEAR_WHY' in line or 'NEAR_NOT' in line:
        print('       ' + line[:260])
