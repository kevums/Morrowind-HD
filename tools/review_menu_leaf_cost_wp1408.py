"""Attribute existing closed menu/world samples to their live leaf-resolution phases."""
from collections import defaultdict
import hashlib
import json
from pathlib import Path
import statistics

from assess_map_menu_wp1355 import records

ROOT = Path(__file__).resolve().parents[1]


def main():
    checked = {}

    def read(path, expected=None):
        path = Path(path).resolve(strict=True)
        raw = path.read_bytes()
        value = hashlib.sha256(raw).hexdigest()
        assert expected is None or expected == value, str(path)
        checked[str(path)] = value
        return raw

    modes = {}
    for mode in ('mono', 'frame-packed'):
        review = json.loads(read(ROOT/f'reports/input/wp1407-candidate-{mode}-review-v1.json'))
        assert review['closed_and_audited'] and review['scoped_checks_passed']
        evidence = Path(review['evidence'])
        closure = json.loads(read(evidence/'host-closure.json'))
        assert closure['owned_processes_stopped']
        tty_path = evidence/'TTY.log'
        tty = read(tty_path, review['checked_files_sha256'][str(tty_path)]).decode('utf-8-sig')
        by_frame = defaultdict(list)
        phases = None
        for row in records(tty, 'OPENMW_PS3_WP1338_LEAF_PHASES'):
            assert row['valid'] == '1' and row['active'] == '0'
            keys = [k for k in row if k.endswith('_us') and k != 'total_us']
            assert sum(int(row[k]) for k in keys) == int(row['total_us'])
            assert phases is None or phases == keys
            phases = keys
            by_frame[int(row['osg_frame'])].append(row)
        groups = {}
        for name, group in review['groups'].items():
            frames = group['frames']
            assert all(f in by_frame for f in frames)
            totals = [{key: sum(int(row[key]) for row in by_frame[f]) for key in ['leaves', 'total_us', *phases]}
                      for f in frames]
            groups[name] = dict(frames=len(frames), callbacks_per_frame=sorted({len(by_frame[f]) for f in frames}),
                median_per_frame={key: statistics.median(row[key] for row in totals) for key in totals[0]},
                binding_lighting_share_of_leaf_time=sum(row['bindings_us']+row['lighting_us'] for row in totals)
                    /sum(row['total_us'] for row in totals))
        modes[mode] = groups
    read(__file__)
    out = ROOT/'reports/renderer/wp1408-menu-leaf-cost-v1.json'
    assert not out.exists()
    out.write_bytes((json.dumps(dict(work_package='WP-1408', current_candidate_eboot=
        'b411f0191e1412f2bb0937d2aa274216c843a709c28c46aabc8f3c453da9aa63', modes=modes,
        live_guest_reads=False, new_runtime=False, gpu_timing=False,
        interpretation='Existing inclusive leaf phases; per-frame sums join stereo callbacks. No causal attribution to uniform lookups alone.',
        checked_files_sha256=checked), indent=2)+'\n').encode())
    for mode, groups in modes.items():
        row = groups['inventory_open']
        print(mode, 'frames='+str(row['frames']), 'callbacks='+str(row['callbacks_per_frame']),
              'binding_lighting_share='+str(row['binding_lighting_share_of_leaf_time']))


if __name__ == '__main__':
    main()
