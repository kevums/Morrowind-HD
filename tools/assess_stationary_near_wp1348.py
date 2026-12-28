#!/usr/bin/env python3
"""Verify closed near-only completion, retained far policy and measured frame costs."""
import argparse
from collections import Counter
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
    parser.add_argument('--southeast-view', action='store_true', help='Verify the separate yaw-only visual fixture; not a same-view timing comparison')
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
    production = read(root / 'reports/renderer/wp1346-runtime-review.json')
    assert production['production_baseline_promoted'] and production['controlled_game_objects'] == 34
    previous = read(root / 'reports/renderer/wp1347-runtime-review.json')
    previous_assessment = read(root / 'reports/renderer/wp1347-nearby-coverage-assessment.json')
    assert previous['diagnostic_runtime_accepted'] and not previous['production_baseline_promoted']
    assert previous_assessment['diagnostic_runtime_accepted'] and previous_assessment['coverage'] == previous['coverage']
    for p, h in previous['checked_files_sha256'].items(): check(p, h)
    assert Path(routing['baseline']) == root / 'reports/runtime/wp1347-nearby-coverage-rpcs3-0001'
    native_audit = read(args.native_audit)
    assert native_audit['work_package'] == 'WP-1348' and native_audit['verification_passed']
    assert native_audit['protected_originals_unchanged'] == 45 and native_audit['reused_native_objects'] == 33
    assert not native_audit['diagnostic_only'] and native_audit['production_candidate']
    native = read(args.native_root / 'candidate-identity.json')
    assert not native['diagnostic_only'] and native['production_candidate'] and native['source_restored'] and not native['allocation_wrappers_linked']
    assert native['baseline_sha256'] == production['native_identity_sha256']
    for name in ('candidate-identity.json', 'EBOOT.BIN'):
        p = check(args.native_root / name)
        assert [h for path, h in native_audit['checked_files_sha256'].items()
            if path.endswith('/' + args.native_root.name + '/' + name)] == [sha(p)]
    eboot_sha = sha(args.native_root / 'EBOOT.BIN')
    stage = read(args.stage / 'result.json')
    assert stage['work_package'] == 'WP-1348-NEARBY-TOWN' and stage['eboot_sha256'] == eboot_sha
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
    before = payloads(root / 'artifacts/diagnostics/wp1347-nearby-coverage-rpcs3-v1')
    current = payloads(args.stage)
    expected_payloads = dict(before, **{'USRDIR/EBOOT.BIN': eboot_sha})
    if args.southeast_view:
        assert stage['camera_yaw_only_fixture_change'] and stage['player_position_unchanged']
        assert stage['player_camera_yaw_degrees'] == 135
        fixture = check(root / 'tests/fixtures/wp1348-seyda-neen-southeast-hands.txt')
        original_fixture = check(root / 'tests/fixtures/wp1330-seyda-neen-street-hands.txt')
        assert fixture.read_text().replace('player->SetAngle z 135\n', '') == original_fixture.read_text()
        expected_payloads['USRDIR/openmw/wp1310-seyda-neen-startup.txt'] = sha(fixture)
        assert stage['startup_script_sha256'] == sha(fixture)
    assert len(before) == len(current) == 411 and current == expected_payloads
    check(args.stage / 'PAYLOAD-SHA256SUMS', stage['payload_manifest_sha256'])
    evidence = Path(routing['candidate'])
    run = load(evidence)
    assert run['runner']['work_package'] == 'WP-1348-NEARBY-TOWN' and run['runtime']['eboot_sha256'] == eboot_sha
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
    coverage = {k: float(v) if k in floats else int(v) for k, v in one('OPENMW_PS3_WP1348_NEARBY_COVERAGE').items()}
    assert coverage['schema'] == 1 and coverage['policy_changed'] == 1 and coverage['invalid_position'] == 0
    assert coverage['registered'] == sum(coverage[k] for k in ('inactive', 'deleted', 'disabled', 'invalid_position', 'resident', 'dormant'))
    last = run['residency']['last']
    assert coverage['registered'] == int(last['residents']) + int(last['dormant'])
    assert coverage['registered_residents'] == int(last['residents']) >= coverage['stationary_target'] == 124
    assert coverage['near_radius'] == 2048 and coverage['activation_radius'] == 3072
    kinds = [{k: int(v) for k, v in r.items()} for r in records(text, 'OPENMW_PS3_WP1348_REFERENCE_KIND')]
    assert len(kinds) == 8 and [r['kind'] for r in kinds] == list(range(8))
    assert all(sum(row[field] for row in kinds) == coverage[field] for field in FIELDS)
    for counts in [coverage, *kinds]:
        for suffix in ('resident', 'dormant'):
            assert 0 <= counts['near_' + suffix] <= counts['eligible_' + suffix] <= counts['radius_' + suffix] <= counts[suffix]
    for row in kinds: row['name'] = KINDS[row['kind']]
    nearest = [{k: v if k == 'id' else float(v) if k in ('distance', 'x', 'y', 'z') else int(v)
        for k, v in r.items()} for r in records(text, 'OPENMW_PS3_WP1348_NEAREST_DORMANT')]
    assert len(nearest) == coverage['nearest_count'] == min(16, coverage['eligible_dormant'])
    assert [r['rank'] for r in nearest] == list(range(1, len(nearest) + 1))
    assert len({r['index'] for r in nearest}) == len(nearest)
    assert [r['distance'] for r in nearest] == sorted(r['distance'] for r in nearest)
    for row in nearest:
        assert 0 <= row['index'] < coverage['registered'] and row['id_truncated'] == 0
        assert abs(math.hypot(row['x'] - coverage['player_x'], row['y'] - coverage['player_y']) - row['distance']) < .02
        assert 0 <= row['distance'] <= coverage['activation_radius'] and 0 <= row['kind'] < 8
        row['kind_name'] = KINDS[row['kind']]
    boundary = {k: int(v) for k, v in one('OPENMW_PS3_WP1348_COVERAGE_BOUNDARY').items()}
    assert boundary['schema'] == 1 and boundary['policy_changed'] == 1 and boundary['elapsed_us'] >= 0
    assert boundary['allocated_after'] - boundary['allocated_before'] == boundary['observer_delta'] == 0
    completion = {k: int(v) for k, v in one('OPENMW_PS3_WP1348_NEAR_COMPLETION').items()}
    assert completion == dict(schema=1, near_only=1, residents=128, stationary_target=124, near_radius=2048, legacy_work=0)
    old_coverage = previous['coverage']
    added = old_coverage['near_dormant']
    assert added == 14 and coverage['near_dormant'] == 0
    for key in ('registered', 'inactive', 'deleted', 'disabled', 'invalid_position', 'stationary_target',
                'near_radius', 'activation_radius', 'player_x', 'player_y', 'player_z'):
        assert coverage[key] == old_coverage[key], (key, coverage[key], old_coverage[key])
    for key in ('registered_residents', 'resident', 'eligible_resident', 'near_resident', 'radius_resident'):
        assert coverage[key] == old_coverage[key] + added, key
    for key in ('dormant', 'eligible_dormant', 'radius_dormant'):
        assert coverage[key] == old_coverage[key] - added, key
    assert coverage['eligible_dormant'] == 43 and coverage['registered_residents'] == 142
    for old, new in zip(previous['reference_kinds'], kinds):
        delta = old['near_dormant']
        assert new['kind'] == old['kind'] and new['near_dormant'] == 0
        for key in FIELDS:
            assert new[key] == old[key] + (delta if key.endswith('_resident') or key == 'resident' else -delta), (key, old, new)
    before_run = load(Path(routing['baseline']))
    sanitize = lambda name: ''.join('_' if ord(c) <= 32 or c == '=' else c for c in name)
    names = lambda rows: Counter(sanitize(r['id']) for r in rows)
    assert names(run['initial']) == names(before_run['initial']) and run['initial']
    original_activations = len(before_run['activated'])
    assert original_activations == 120 and len(run['activated']) == original_activations + added
    assert names(run['activated'][:original_activations]) == names(before_run['activated'])
    extra = run['activated'][original_activations:]
    expected_extra = [r for r in previous_assessment['nearest_eligible_dormant'] if r['distance'] <= 2048]
    assert len(expected_extra) == added and names(extra) == names(expected_extra)
    assert all(0 <= float(r['distance']) <= 2048 and float(r['player_x']) == coverage['player_x']
        and float(r['player_y']) == coverage['player_y'] for r in extra)
    assert all(int(r['available_before']) >= 8388608 for r in extra)
    updates = records(text, 'OPENMW_PS3_EXTERIOR_RESIDENCY_UPDATE')
    assert updates and all(0 <= int(r['activated']) <= 8 and r['memory_blocked'] == '0' and r['retired'] == '0' for r in updates)
    completion_updates = [r for r in updates if int(r['residents']) > completion['residents']]
    assert [int(r['activated']) for r in completion_updates] == [8, 6]
    assert [int(r['residents']) for r in completion_updates] == [136, 142]
    assert run['residency']['blocked_samples'] == 0
    frame_cost = analyze(text, routing['early_primary_passes'] + routing['late_primary_passes'],
        extra_excluded=(coverage['frame'], coverage['frame'] + 1))
    baseline_cost = read(root / 'reports/renderer/wp1347-wp1346-frame-cost.json')
    assert baseline_cost['timing_partitions_passed'] and baseline_cost['baseline'] == 'WP-1346'
    for p, h in baseline_cost['checked_files_sha256'].items(): check(p, h)
    check(Path(__file__)); check(root / 'tools/nearby_coverage_frame_cost_wp1347.py')
    diagnostic_cost = previous_assessment['frame_cost']
    assert diagnostic_cost['timing_partitions_passed']
    comparison = dict(candidate_wp1348=frame_cost['ordinary_engine_phase_median_us'],
        production_wp1346=baseline_cost['ordinary_engine_phase_median_us'],
        diagnostic_wp1347=diagnostic_cost['ordinary_engine_phase_median_us'],
        same_camera_yaw=not args.southeast_view,
        isolated_speedup_proven=False, physical_ps3_fps_proven=False)
    accepted = routing['sampled_callback_routing_passed'] and frame_cost['timing_partitions_passed']
    report = dict(work_package='WP-1348', near_completion_runtime_accepted=accepted, coverage=coverage,
        fixture_view='southeast' if args.southeast_view else 'north',
        reference_kinds=kinds, nearest_eligible_dormant=nearest, observer=boundary, frame_cost=frame_cost,
        completion=completion, added_near_references=extra, completion_updates=completion_updates,
        coverage_comparison_passed=True, retained_far_policy_passed=True, engine_phase_comparison=comparison,
        baseline_frame_cost=baseline_cost, residency=run['residency'],
        elapsed_seconds=run['runtime']['elapsed_seconds'], fatal_lines=run['runtime']['fatal_lines'], enomem_lines=run['runtime']['cell_enomem_lines'],
        nonempty_hand_rows=routing['nonempty_hand_rows'], production_baseline='WP-1346', production_baseline_promoted=False,
        hardware_package_promoted=False, physical_ps3_evidence=False, full_nearby_parity_proven=False, visual_review_required=True,
        limits=['Eligibility is the current loading policy, not proof of screen visibility or occlusion.',
            'Distances are planar reference-origin distances, matching the current policy; object extents and camera view are not tested.',
            'The final snapshot proves completion of eligible near references for this fixture only; it does not prove coverage during movement or other cells.',
            'Dormant records outside the eligible area are not counted as missing nearby objects.'],
        checked_files_sha256=checked)
    args.output.write_bytes((json.dumps(report, indent=2) + '\n').encode())
    print(json.dumps(dict(accepted=accepted, coverage=coverage, observer=boundary, engine_phase_comparison=comparison)))
    if not accepted: raise SystemExit(1)


if __name__ == '__main__':
    main()
