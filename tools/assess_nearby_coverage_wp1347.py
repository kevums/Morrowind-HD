#!/usr/bin/env python3
"""Verify a closed live-reference census and unchanged WP1346 rendering policy."""
import argparse
import json
import math
from pathlib import Path, PurePosixPath

from assess_additive_particle_fog_wp1319 import records, sha
from compare_live_cache_town_wp1314 import load
from nearby_coverage_frame_cost_wp1347 import analyze

KINDS = ('npc', 'creature', 'door', 'static', 'activator', 'container', 'light', 'other')
FIELDS = ('resident', 'dormant', 'eligible_resident', 'eligible_dormant',
    'near_resident', 'near_dormant', 'radius_resident', 'radius_dormant')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--routing-report', type=Path, required=True)
    parser.add_argument('--native-audit', type=Path, required=True)
    parser.add_argument('--native-root', type=Path, required=True)
    parser.add_argument('--stage', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists(): parser.error('Output must be new')
    root = Path(__file__).resolve().parents[1]
    checked = {}
    def check(path, expected=None):
        p = Path(path).resolve(strict=True); h = sha(p)
        if expected is not None and h != expected: raise RuntimeError('Evidence changed: ' + str(p))
        checked[str(p)] = h
        return p
    def read(path): return json.loads(check(path).read_bytes())
    routing = read(args.routing_report)
    assert routing['expected_payload_count'] == 411 and routing['hands_required']
    for p, h in routing['checked_files_sha256'].items(): check(p, h)
    previous = read(root / 'reports/renderer/wp1346-runtime-review.json')
    assert previous['production_baseline_promoted'] and previous['controlled_game_objects'] == 34
    for p, h in previous['checked_files_sha256'].items(): check(p, h)
    assert Path(routing['baseline']) == root / 'reports/runtime/wp1346-collision-pools-rpcs3-0001'
    native_audit = read(args.native_audit)
    assert native_audit['work_package'] == 'WP-1347' and native_audit['verification_passed']
    assert native_audit['protected_originals_unchanged'] == 45 and native_audit['reused_native_objects'] == 33
    assert native_audit['diagnostic_only'] and not native_audit['production_candidate']
    native = read(args.native_root / 'candidate-identity.json')
    assert native['diagnostic_only'] and native['source_restored'] and not native['allocation_wrappers_linked']
    assert native['baseline_sha256'] == previous['native_identity_sha256']
    for name in ('candidate-identity.json', 'EBOOT.BIN'):
        p = check(args.native_root / name)
        assert [h for path, h in native_audit['checked_files_sha256'].items()
            if path.endswith('/' + args.native_root.name + '/' + name)] == [sha(p)]
    eboot_sha = sha(args.native_root / 'EBOOT.BIN')
    stage = read(args.stage / 'result.json')
    assert stage['work_package'] == 'WP-1347-NEARBY-TOWN' and stage['eboot_sha256'] == eboot_sha
    assert not stage['distant_terrain_enabled'] and not stage['object_paging_enabled']
    def payloads(directory):
        result = {}
        for line in check(directory / 'PAYLOAD-SHA256SUMS').read_text().splitlines():
            h, name = line.split('  ./', 1); path = PurePosixPath(name)
            assert len(h) == 64 and all(c in '0123456789abcdef' for c in h)
            assert not path.is_absolute() and '..' not in path.parts and name not in result
            p = (directory / 'stage' / path).resolve(strict=True)
            assert p.is_relative_to((directory / 'stage').resolve())
            check(p, h); result[name] = h
        return result
    before = payloads(root / 'artifacts/diagnostics/wp1346-collision-pools-rpcs3-v1')
    current = payloads(args.stage)
    assert len(before) == len(current) == 411 and current == dict(before, **{'USRDIR/EBOOT.BIN': eboot_sha})
    check(args.stage / 'PAYLOAD-SHA256SUMS', stage['payload_manifest_sha256'])
    evidence = Path(routing['candidate'])
    run = load(evidence)
    assert run['runner']['work_package'] == 'WP-1347-NEARBY-TOWN' and run['runtime']['eboot_sha256'] == eboot_sha
    assert all(run['runner'][k] for k in ('runtime_stopped', 'runtime_collected', 'input_state_restored', 'temporary_profile_removed'))
    closed = read(evidence / 'post-run-payload-audit.json')
    assert closed['passed'] and closed['payload_count'] == 411 and closed['owner_count'] == 6
    text = check(evidence / 'TTY.log').read_text()
    baseline_text = check(Path(routing['baseline']) / 'TTY.log').read_text()
    marker = 'OPENMW_PS3_WP1120_DISTANT_NATURAL_CONTROL'
    assert records(text, marker) == records(baseline_text, marker) and len(records(text, marker)) == 1
    assert records(text, 'OPENMW_PS3_WP1346_COLLISION_POOLS') == records(baseline_text, 'OPENMW_PS3_WP1346_COLLISION_POOLS')
    def one(marker):
        values = records(text, marker); assert len(values) == 1, (marker, len(values)); return values[0]
    floats = ('player_x', 'player_y', 'player_z', 'near_radius', 'activation_radius')
    coverage = {k: float(v) if k in floats else int(v) for k, v in one('OPENMW_PS3_WP1347_NEARBY_COVERAGE').items()}
    assert coverage['schema'] == 1 and coverage['policy_changed'] == 0 and coverage['invalid_position'] == 0
    assert coverage['registered'] == sum(coverage[k] for k in ('inactive', 'deleted', 'disabled', 'invalid_position', 'resident', 'dormant'))
    last = run['residency']['last']
    assert coverage['registered'] == int(last['residents']) + int(last['dormant'])
    assert coverage['registered_residents'] == int(last['residents']) >= coverage['stationary_target'] == 124
    assert coverage['near_radius'] == 2048 and coverage['activation_radius'] == 3072
    kinds = [{k: int(v) for k, v in r.items()} for r in records(text, 'OPENMW_PS3_WP1347_REFERENCE_KIND')]
    assert len(kinds) == 8 and [r['kind'] for r in kinds] == list(range(8))
    assert all(sum(row[field] for row in kinds) == coverage[field] for field in FIELDS)
    for counts in [coverage, *kinds]:
        for suffix in ('resident', 'dormant'):
            assert 0 <= counts['near_' + suffix] <= counts['eligible_' + suffix] <= counts['radius_' + suffix] <= counts[suffix]
    for row in kinds: row['name'] = KINDS[row['kind']]
    nearest = [{k: v if k == 'id' else float(v) if k in ('distance', 'x', 'y', 'z') else int(v)
        for k, v in r.items()} for r in records(text, 'OPENMW_PS3_WP1347_NEAREST_DORMANT')]
    assert len(nearest) == coverage['nearest_count'] == min(16, coverage['eligible_dormant'])
    assert [r['rank'] for r in nearest] == list(range(1, len(nearest) + 1))
    assert len({r['index'] for r in nearest}) == len(nearest)
    assert [r['distance'] for r in nearest] == sorted(r['distance'] for r in nearest)
    for row in nearest:
        assert 0 <= row['index'] < coverage['registered'] and row['id_truncated'] == 0
        assert abs(math.hypot(row['x'] - coverage['player_x'], row['y'] - coverage['player_y']) - row['distance']) < .02
        assert 0 <= row['distance'] <= coverage['activation_radius'] and 0 <= row['kind'] < 8
        row['kind_name'] = KINDS[row['kind']]
    boundary = {k: int(v) for k, v in one('OPENMW_PS3_WP1347_COVERAGE_BOUNDARY').items()}
    assert boundary['schema'] == 1 and boundary['policy_changed'] == 0 and boundary['elapsed_us'] >= 0
    assert boundary['allocated_after'] - boundary['allocated_before'] == boundary['observer_delta'] == 0
    frame_cost = analyze(text, routing['early_primary_passes'] + routing['late_primary_passes'],
        extra_excluded=(coverage['frame'], coverage['frame'] + 1))
    baseline_cost = read(root / 'reports/renderer/wp1347-wp1346-frame-cost.json')
    assert baseline_cost['timing_partitions_passed'] and baseline_cost['baseline'] == 'WP-1346'
    for p, h in baseline_cost['checked_files_sha256'].items(): check(p, h)
    check(Path(__file__)); check(root / 'tools/nearby_coverage_frame_cost_wp1347.py')
    accepted = routing['sampled_callback_routing_passed'] and frame_cost['timing_partitions_passed']
    report = dict(work_package='WP-1347', diagnostic_runtime_accepted=accepted, coverage=coverage,
        reference_kinds=kinds, nearest_eligible_dormant=nearest, observer=boundary, frame_cost=frame_cost,
        baseline_frame_cost=baseline_cost, residency=run['residency'],
        elapsed_seconds=run['runtime']['elapsed_seconds'], fatal_lines=run['runtime']['fatal_lines'], enomem_lines=run['runtime']['cell_enomem_lines'],
        nonempty_hand_rows=routing['nonempty_hand_rows'], production_baseline='WP-1346', production_baseline_promoted=False,
        hardware_package_promoted=False, physical_ps3_evidence=False, full_nearby_parity_proven=False, visual_review_required=True,
        limits=['Eligibility is the current loading policy, not proof of screen visibility or occlusion.',
            'Distances are planar reference-origin distances, matching the current policy; object extents and camera view are not tested.',
            'The one snapshot follows the stationary target; it does not prove coverage during movement or other cells.',
            'Dormant records outside the eligible area are not counted as missing nearby objects.'],
        checked_files_sha256=checked)
    args.output.write_bytes((json.dumps(report, indent=2) + '\n').encode())
    print(json.dumps(dict(accepted=accepted, coverage=coverage, observer=boundary, nearest=nearest[:4])))
    if not accepted: raise SystemExit(1)


if __name__ == '__main__':
    main()
