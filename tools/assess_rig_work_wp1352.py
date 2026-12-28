#!/usr/bin/env python3
"""Verify closed rig-work statistics against the WP1351 diagnostic near set."""
import argparse
from collections import Counter
import json
import math
import statistics
from pathlib import Path, PurePosixPath

from assess_additive_particle_fog_wp1319 import records, sha
from compare_live_cache_town_wp1314 import load
from nearby_coverage_frame_cost_wp1347 import analyze
from viewer_partition_wp1351 import analyze_viewer
from rig_work_partition_wp1352 import analyze_rigs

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
    previous = read(root / 'reports/renderer/wp1351-runtime-review.json')
    previous_assessment = read(root / 'reports/renderer/wp1351-viewer-stats-assessment.json')
    assert not previous['production_baseline_promoted'] and previous['viewer_stats_runtime_accepted']
    assert previous_assessment['viewer_stats_runtime_accepted']
    for p, h in previous['checked_files_sha256'].items(): check(p, h)
    assert Path(routing['baseline']) == root / 'reports/runtime/wp1351-viewer-stats-rpcs3-0001'
    native_audit = read(args.native_audit)
    assert native_audit['work_package'] == 'WP-1352' and native_audit['verification_passed']
    assert native_audit['protected_originals_unchanged'] == 48 and native_audit['reused_native_objects'] == 33
    assert native_audit['diagnostic_only'] and not native_audit['production_candidate']
    native = read(args.native_root / 'candidate-identity.json')
    assert native['diagnostic_only'] and not native['production_candidate'] and native['source_restored'] and not native['allocation_wrappers_linked']
    assert native['baseline_sha256'] == previous['native_identity_sha256']
    for name in ('candidate-identity.json', 'EBOOT.BIN'):
        p = check(args.native_root / name)
        assert [h for path, h in native_audit['checked_files_sha256'].items()
            if path.endswith('/' + args.native_root.name + '/' + name)] == [sha(p)]
    eboot_sha = sha(args.native_root / 'EBOOT.BIN')
    stage = read(args.stage / 'result.json')
    assert stage['work_package'] == 'WP-1352-NEARBY-TOWN' and stage['eboot_sha256'] == eboot_sha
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
    before = payloads(root / 'artifacts/diagnostics/wp1351-viewer-stats-rpcs3-v1')
    current = payloads(args.stage)
    expected_payloads = dict(before, **{'USRDIR/EBOOT.BIN': eboot_sha})
    assert len(before) == len(current) == 411 and current == expected_payloads
    check(args.stage / 'PAYLOAD-SHA256SUMS', stage['payload_manifest_sha256'])
    evidence = Path(routing['candidate'])
    run = load(evidence)
    assert run['runner']['work_package'] == 'WP-1352-NEARBY-TOWN' and run['runtime']['eboot_sha256'] == eboot_sha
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
    assert {k:v for k,v in coverage.items() if k != 'frame'} == {
        k:v for k,v in previous_assessment['coverage'].items() if k != 'frame'}
    assert coverage['near_dormant'] == 0 and coverage['near_resident'] == 141
    assert kinds == previous_assessment['reference_kinds'] and nearest == previous_assessment['nearest_eligible_dormant']
    before_run = load(Path(routing['baseline']))
    names = lambda rows: Counter(r['id'] for r in rows)
    assert run['initial'] and names(run['initial']) == names(before_run['initial'])
    assert len(run['activated']) == 134 and names(run['activated']) == names(before_run['activated'])
    assert all(int(r['available_before']) >= 8388608 for r in run['activated'])
    updates = records(text, 'OPENMW_PS3_EXTERIOR_RESIDENCY_UPDATE')
    old_updates = records(baseline_text, 'OPENMW_PS3_EXTERIOR_RESIDENCY_UPDATE')
    update_keys = ('activated', 'retired', 'residents', 'dormant', 'memory_blocked', 'activation_radius', 'retirement_radius')
    assert [{k:r[k] for k in update_keys} for r in updates] == [{k:r[k] for k in update_keys} for r in old_updates]
    assert all(0 <= int(r['activated']) <= 8 and r['memory_blocked'] == '0' and r['retired'] == '0' for r in updates)
    assert run['residency']['blocked_samples'] == 0
    frame_cost = analyze(text, routing['early_primary_passes'] + routing['late_primary_passes'],
        extra_excluded=(coverage['frame'], coverage['frame'] + 1))
    baseline_cost = previous_assessment['frame_cost']
    def settled_world_cost(tty, cost, observed_frame):
        rows = records(tty, 'OPENMW_PS3_WP1335_ENGINE_PHASE')
        selected = [r for r in rows if int(r['frame']) > observed_frame + 1
            and r['frame'] == r['end_frame'] and int(r['frame']) not in cost['excluded_frames']]
        assert len(selected) >= 180
        values = sorted(int(r['world_us']) for r in selected)
        return dict(samples=len(values), first_frame=int(selected[0]['frame']), last_frame=int(selected[-1]['frame']),
            total_us=sum(values), mean_us=statistics.mean(values), median_us=statistics.median(values),
            p90_us=values[int((len(values) - 1) * .9)], minimum_us=values[0], maximum_us=values[-1],
            simulation_delta_range=[min(float(r['simulation_seconds']) for r in selected), max(float(r['simulation_seconds']) for r in selected)])
    settled = dict(baseline=settled_world_cost(baseline_text, baseline_cost, previous_assessment['coverage']['frame']),
        candidate=settled_world_cost(text, frame_cost, coverage['frame']), native_scan_count_directly_measured=False,
        limits='World-phase CPU intervals after near completion, excluding readbacks and census. Host scheduling and other world work can vary; these are not hardware FPS.')
    settled['observed_mean_reduction_us'] = settled['baseline']['mean_us'] - settled['candidate']['mean_us']
    settled['observed_mean_reduction_fraction'] = settled['observed_mean_reduction_us'] / settled['baseline']['mean_us']
    settled['observed_world_mean_lower'] = settled['candidate']['mean_us'] < settled['baseline']['mean_us']
    check(Path(__file__)); check(root / 'tools/nearby_coverage_frame_cost_wp1347.py')
    comparison = dict(candidate_wp1352=frame_cost['ordinary_engine_phase_median_us'],
        diagnostic_wp1351=baseline_cost['ordinary_engine_phase_median_us'], same_camera_yaw=True,
        isolated_speedup_proven=False, physical_ps3_fps_proven=False)
    uniform_phases = {}
    for phase in ('bindings', 'lighting'):
        old = baseline_cost['leaf_cost_per_entry'][phase]
        new = frame_cost['leaf_cost_per_entry'][phase]
        uniform_phases[phase] = dict(baseline=old, candidate=new,
            observed_mean_reduction_fraction=1 - new['mean_us_per_entry'] / old['mean_us_per_entry'])
    uniform_phases['limits'] = 'Per-entry CPU wall intervals in separately run emulator sessions; varying actor work and host scheduling prevent an isolated hardware speedup claim.'
    viewer_partition = analyze_viewer(text, frame_cost)
    check(root / 'tools/viewer_partition_wp1351.py')
    check(root / 'tools/rig_work_partition_wp1352.py')
    rig_partition = analyze_rigs(text, frame_cost)
    accepted = routing['sampled_callback_routing_passed'] and frame_cost['timing_partitions_passed'] and viewer_partition['partition_passed'] and rig_partition['partition_passed']
    report = dict(work_package='WP-1352', rig_work_runtime_accepted=accepted, rig_partition=rig_partition, coverage=coverage,
        diagnostic_only=True, production_candidate=False, viewer_partition=viewer_partition, fixture_view='north', settled_world_cost=settled, uniform_phase_comparison=uniform_phases,
        reference_kinds=kinds, nearest_eligible_dormant=nearest, observer=boundary, frame_cost=frame_cost,
        completion=completion, near_set_preserved=True, loading_updates_preserved=True,
        coverage_comparison_passed=True, retained_far_policy_passed=True, engine_phase_comparison=comparison,
        baseline_frame_cost=baseline_cost, residency=run['residency'],
        elapsed_seconds=run['runtime']['elapsed_seconds'], fatal_lines=run['runtime']['fatal_lines'], enomem_lines=run['runtime']['cell_enomem_lines'],
        nonempty_hand_rows=routing['nonempty_hand_rows'], production_baseline='WP-1350', production_baseline_promoted=False,
        hardware_package_promoted=False, physical_ps3_evidence=False, full_nearby_parity_proven=False, visual_review_required=True,
        limits=['Eligibility is the current loading policy, not proof of screen visibility or occlusion.',
            'Distances are planar reference-origin distances, matching the current policy; object extents and camera view are not tested.',
            'The final snapshot proves completion of eligible near references for this fixture only; it does not prove coverage during movement or other cells.',
            'Dormant records outside the eligible area are not counted as missing nearby objects.'],
        checked_files_sha256=checked)
    args.output.write_bytes((json.dumps(report, indent=2) + '\n').encode())
    print(json.dumps(dict(accepted=accepted, coverage=coverage, observer=boundary, engine_phase_comparison=comparison, viewer_partition=viewer_partition, rig_summary=rig_partition["summary"])))
    if not accepted: raise SystemExit(1)


if __name__ == '__main__':
    main()
