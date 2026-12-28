#!/usr/bin/env python3
"""Assess primitive validation reuse, scene preservation and renderer costs from closed native evidence."""
import argparse
import json
import statistics
from pathlib import Path

from assess_additive_particle_fog_wp1319 import records, sha


ENGINE_PHASES = ('prelude', 'input', 'sound', 'lua_sync', 'state', 'scripts', 'mechanics',
    'gameplay_input', 'physics', 'world', 'tes3mp', 'gui', 'resources', 'events', 'update',
    'tracked_hands', 'focus', 'lua_start', 'rendering', 'lua_finish')
LOOP_PHASES = ('advance', 'engine', 'post', 'limiter')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--routing-report', type=Path, required=True)
    parser.add_argument('--native-audit', type=Path, required=True)
    parser.add_argument('--stage', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists(): parser.error('Output must be new')
    checked = {}
    def check(path, expected=None):
        p = Path(path).resolve(strict=True)
        h = sha(p)
        if expected is not None and h != expected: raise ValueError('Changed evidence: ' + str(p))
        checked[str(p)] = h
        return p
    def read(path): return json.loads(check(path).read_bytes())
    routing = read(args.routing_report)
    for p, h in routing['checked_files_sha256'].items(): check(p, h)
    native = read(args.native_audit)
    assert native['verification_passed'] and native['protected_originals_unchanged'] == 40
    evidence = Path(routing['candidate'])
    runner = read(evidence / 'wp1310-runner-result.json')
    assert all(runner[k] for k in ('runtime_stopped', 'runtime_collected', 'input_state_restored'))
    executable_hashes = [h for p, h in native['checked_files_sha256'].items() if p.endswith('/EBOOT.BIN')]
    assert executable_hashes == [runner['expected_eboot_sha256']]
    staged = read(args.stage / 'result.json')
    assert staged['work_package'] == runner['work_package'] == 'WP-1337-NEARBY-TOWN'
    assert staged['eboot_sha256'] == runner['expected_eboot_sha256']
    assert not staged['distant_terrain_enabled'] and not staged['object_paging_enabled']
    root = Path(__file__).resolve().parents[1]
    baseline_settings = check(root / 'artifacts/diagnostics/wp1336-render-work-rpcs3-v1/stage/USRDIR/config/openmw/settings.cfg')
    check(args.stage / 'stage/USRDIR/config/openmw/settings.cfg', sha(baseline_settings))
    assert staged['startup_script_sha256'] == '05b60ee5a2a2d690423c13dd82940e5dddd90f91ba07a32cb64020238f70862f'
    text = check(evidence / 'TTY.log').read_text()
    def phase_rows(marker):
        return [{k: float(v) if k == 'simulation_seconds' else int(v) for k, v in r.items()}
            for r in records(text, marker)]
    engines = phase_rows('OPENMW_PS3_WP1335_ENGINE_PHASE')
    loops = phase_rows('OPENMW_PS3_WP1335_LOOP_PHASE')
    assert len(engines) == len(loops) and 192 <= len(engines) <= 256
    assert [r['sample'] for r in engines] == list(range(1, len(engines) + 1))
    assert [r['sample'] for r in loops] == [r['sample'] for r in engines]
    for rows, phases in ((engines, ENGINE_PHASES), (loops, LOOP_PHASES)):
        assert len({r['frame'] for r in rows}) == len(rows)
        assert [r['frame'] for r in rows] == sorted(r['frame'] for r in rows)
        for r in rows:
            assert r['monotonic'] == 1 and r['end_frame'] >= r['frame']
            assert all(r[p + '_us'] >= 0 for p in phases)
            assert sum(r[p + '_us'] for p in phases) == r['total_us']
    for engine, loop in zip(engines, loops):
        assert engine['frame'] == loop['frame'] and engine['end_frame'] <= loop['end_frame']
        assert loop['engine_us'] >= engine['total_us']
        assert engine['caught_exception'] == 0
    by_frame = {r['frame']: r for r in engines if r['frame'] == r['end_frame']}
    late_joins = []
    for scene in routing['late_primary_passes']:
        frame = int(scene['osg_frame'])
        assert frame in by_frame
        late_joins.append(dict(scene_sample=int(scene['sample']), frame=frame,
            engine_sample=by_frame[frame]['sample'], rendering_us=by_frame[frame]['rendering_us'],
            scene_callback_us=int(scene['callback_us'])))
    def summarize(rows, phases):
        total = sum(r['total_us'] for r in rows)
        return {p: dict(total_us=sum(r[p + '_us'] for r in rows),
            share=sum(r[p + '_us'] for r in rows) / total,
            median_us=statistics.median(r[p + '_us'] for r in rows),
            min_us=min(r[p + '_us'] for r in rows), max_us=max(r[p + '_us'] for r in rows))
            for p in phases}
    capture_frames = {int(r['frame']) for marker in ('OPENMW_PS3_WP1298_NEARBY_READBACK',
        'OPENMW_PS3_WP1324_LATE_READBACK') for r in records(text, marker) if r['captured'] == '1'}
    assert len(capture_frames) == 4
    ordinary_engines = [r for r in engines if r['frame'] == r['end_frame']
        and r['frame'] not in capture_frames]
    ordinary_frames = {r['frame'] for r in ordinary_engines}
    ordinary_loops = [r for r in loops if r['frame'] in ordinary_frames]
    assert len(ordinary_engines) >= 188
    kinds = ('world_callback', 'shader_dispatch', 'resource_emit', 'geometry_ensure', 'texture_ensure',
        'ui_submit', 'frame_begin', 'frame_present', 'flip_wait', 'idle_wait', 'cadence', 'hand_targets')
    work = phase_rows('OPENMW_PS3_WP1336_RENDER_WORK')
    assert len(work) == len(engines)
    partitions = []
    for row, engine in zip(work, engines):
        assert row['sample'] == engine['sample'] and row['frame'] == engine['frame']
        assert row['valid'] == 1 and row['active_scopes'] == 0
        assert all(row[k + '_us'] >= 0 and row[k + '_calls'] >= 0 for k in kinds)
        assert all(row[k + '_calls'] > 0 for k in ('world_callback', 'shader_dispatch', 'resource_emit',
            'ui_submit', 'frame_begin', 'frame_present', 'cadence'))
        row['total_us'] = engine['rendering_us']
        part = dict(frame=row['frame'], sample=row['sample'], total_us=row['total_us'])
        for key in ('geometry_ensure', 'texture_ensure', 'hand_targets', 'ui_submit', 'flip_wait', 'idle_wait', 'cadence'):
            part[key + '_us'] = row[key + '_us']
        part.update(world_extract_other_us=row['world_callback_us'] - row['shader_dispatch_us'] - row['hand_targets_us'],
            shader_route_us=row['shader_dispatch_us'] - row['resource_emit_us'],
            resource_other_us=row['resource_emit_us'] - row['geometry_ensure_us'] - row['texture_ensure_us'],
            frame_begin_other_us=row['frame_begin_us'] - row['flip_wait_us'],
            frame_present_other_us=row['frame_present_us'] - row['cadence_us'] - row['idle_wait_us'],
            viewer_unattributed_us=engine['rendering_us'] - row['world_callback_us'] - row['ui_submit_us']
                - row['frame_begin_us'] - row['frame_present_us'])
        partitions.append(part)
    partition_keys = tuple(k[:-3] for k in partitions[0] if k.endswith('_us') and k != 'total_us')
    assert all(sum(p[k + '_us'] for k in partition_keys) == p['total_us'] for p in partitions)
    partition_nonnegative = all(p[k + '_us'] >= 0 for p in partitions for k in partition_keys)
    assert all(r['left'] == r['right'] == '0' for r in routing['early_primary_passes'] + routing['late_primary_passes'])
    ordinary_work = [r for r in work if r['frame'] in ordinary_frames]
    ordinary_partitions = [r for r in partitions if r['frame'] in ordinary_frames]
    resource_rows = records(text, 'OPENMW_PS3_WP1333_RESOURCE_PASS')
    resources = []
    for later, key in ((0, 'early_primary_passes'), (1, 'late_primary_passes')):
        for scene in routing[key]:
            match = [r for r in resource_rows if r['main_scene'] == '1' and int(r['later']) == later
                and r['sample'] == scene['sample'] and r['frame'] == scene['frame']]
            assert len(match) == 1
            resources.append({k: int(v) for k, v in match[0].items()})
    assert len(resources) == 19
    totals = {k: sum(r[k] for r in resources) for k in ('geometry_uploads', 'geometry_invalidations',
        'geometry_evictions', 'vertex_staging_bytes', 'texture_uploads', 'texture_evictions', 'texture_staging_bytes')}
    assert all(r['geometry_invalidations'] >= r['geometry_evictions'] for r in resources)
    index_rows = phase_rows('OPENMW_PS3_WP1337_INDEX_VALIDATION')
    selected_indices = []
    for scene in routing['early_primary_passes'] + routing['late_primary_passes']:
        matches = [row for row in index_rows if row['osg_frame'] == int(scene['osg_frame'])]
        assert len(matches) == 1
        row = matches[0]
        assert row['requests'] == row['hits'] + row['scans'] and row['requests'] > 0
        assert row['requested_indices'] >= row['scanned_indices'] >= 0
        assert row['rejected'] == 0 and row['capacity'] == 256
        selected_indices.append(row)
    assert len(selected_indices) == 19 and len({r['cache_bytes'] for r in selected_indices}) == 1
    index_totals = {key: sum(r[key] for r in selected_indices) for key in
        ('requests', 'hits', 'scans', 'requested_indices', 'scanned_indices', 'rejected', 'replacements')}
    avoided_indices = index_totals['requested_indices'] - index_totals['scanned_indices']
    assert avoided_indices > 0 and index_totals['hits'] > 0
    baseline_timing = read(root / 'reports/renderer/wp1336-render-work-assessment.json')
    assert baseline_timing['timing_assessment_passed']
    comparison = {}
    for kind in ('world_extract_other', 'viewer_unattributed', 'resource_other'):
        before = baseline_timing['ordinary_partition_summary'][kind]
        after = summarize(ordinary_partitions, partition_keys)[kind]
        comparison[kind] = dict(before_median_us=before['median_us'], after_median_us=after['median_us'],
            median_ratio=after['median_us'] / before['median_us'])
    check(Path(__file__))
    report = dict(work_package='WP-1337', timing_assessment_passed=routing['sampled_callback_routing_passed'] and partition_nonnegative,
        candidate=str(evidence), engine_rows=engines, loop_rows=loops, render_work_rows=work,
        mono_partition_nonnegative=partition_nonnegative, render_partition_rows=partitions,
        index_validation_rows=selected_indices, index_validation_totals=index_totals,
        indices_not_rescanned=avoided_indices, index_scan_reduction=avoided_indices / index_totals['requested_indices'],
        validation_cache_bytes=selected_indices[0]['cache_bytes'], ordinary_partition_comparison=comparison,
        validation_scan_work_reduced=True,
        ordinary_inclusive_work_summary=summarize(ordinary_work, kinds),
        ordinary_partition_summary=summarize(ordinary_partitions, partition_keys),
        ordinary_scope_calls={k: sum(r[k + '_calls'] for r in ordinary_work) for k in kinds},
        engine_phase_summary=summarize(engines, ENGINE_PHASES), loop_phase_summary=summarize(loops, LOOP_PHASES),
        capture_frames=sorted(capture_frames), ordinary_timing_frames=len(ordinary_engines),
        engine_summary_without_capture_or_nested_frames=summarize(ordinary_engines, ENGINE_PHASES),
        loop_summary_without_capture_or_nested_frames=summarize(ordinary_loops, LOOP_PHASES),
        late_scene_joins=late_joins, sampled_resource_totals=totals,
        sampled_geometry_non_capacity_invalidations=totals['geometry_invalidations'] - totals['geometry_evictions'],
        frame_span=[engines[0]['frame'], engines[-1]['frame']], measured_frames=len(engines),
        engine_rows_with_nested_viewer_frames=sum(r['frame'] != r['end_frame'] for r in engines),
        limits=['CPU wall time includes synchronous waits, diagnostic work and OS scheduling.',
            'Engine timing output is outside its own total and inside the outer loop engine bucket.',
            'Loop timing output is outside the loop total; neither total is displayed FPS.',
            'Rendering includes all viewer traversals, native drawing and waits within that call.',
            'The simulation interval may be capped at 200 ms; it is not measured frame duration.',
            'RPCS3 uses the static interpreter; no physical PS3 timings or speedup are established.',
            'Renderer counters are inclusive; summing nested raw categories double-counts time.',
            'The mono partition subtracts source-nested work; nonnegative arithmetic is required before interpreting it.',
            'Viewer unattributed time includes work outside the named scopes and is not a pure cull-time measurement.',
            'The native swap hook begins the next native frame before engine rendering returns; frame_begin includes that work.',
            'Per-scope clocks and atomic accounting add diagnostic overhead; they do not add GPU waits.',
            'Cache counters compare actual scanned indices to indices requested by the same candidate draw calls.',
            'Before/after wall times have different actor activity and loading and do not establish whole-frame speedup.'],
        gpu_execution_time_measured=False, frame_rate_targets_proven=False, performance_gain_proven=False,
        physical_ps3_evidence=False, hardware_package_promoted=False, checked_files_sha256=checked)
    args.output.write_bytes((json.dumps(report, indent=2) + '\n').encode())
    if not routing['sampled_callback_routing_passed']: raise RuntimeError('Scene/hand gate failed')
    print(json.dumps(report['ordinary_partition_summary']))
    if not partition_nonnegative: raise RuntimeError('Mono scope hierarchy is not supported by this run')
    print('WP1337_INDEX_VALIDATION_ASSESSMENT_PASS frames=' + str(len(engines)))


if __name__ == '__main__': main()
