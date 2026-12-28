"""Join existing OSG traversal intervals to the native CPU scopes on a serial viewer."""
import math
import statistics
from assess_additive_particle_fog_wp1319 import records


def analyze_viewer(text, frame_cost):
    def numeric(marker):
        return [{k: float(v) if k.endswith('_us') else int(v) for k, v in r.items()}
            for r in records(text, marker)]
    viewers = numeric('OPENMW_PS3_WP1351_VIEWER_STATS')
    cameras = numeric('OPENMW_PS3_WP1351_CAMERA_STATS')
    engines = {int(r['sample']): r for r in records(text, 'OPENMW_PS3_WP1335_ENGINE_PHASE')}
    work = {int(r['sample']): r for r in records(text, 'OPENMW_PS3_WP1336_RENDER_WORK')}
    assert len(viewers) == len(engines) == len(work) == 256
    assert [r['sample'] for r in viewers] == list(range(1, 257))
    grouped = {}
    for camera in cameras: grouped.setdefault(camera['sample'], []).append(camera)
    assert set(grouped) == set(engines)
    partitions = []
    for row in viewers:
        sample = row['sample']; engine = engines[sample]; costs = work[sample]
        assert row['frame'] == int(engine['frame']) and row['end_frame'] == int(engine['end_frame'])
        assert row['schema'] == row['valid'] == row['single_threaded'] == row['flags_restored'] == 1
        assert row['overflow'] == row['threading_model'] == 0 and row['capacity'] == 8
        assert row['setup_us'] >= 0 and row['read_restore_us'] >= 0
        current = grouped[sample]
        assert 1 <= len(current) == row['cameras'] <= 8
        assert [c['camera'] for c in current] == list(range(len(current)))
        intervals = []
        for camera in current:
            assert camera['schema'] == camera['valid'] == 1 and camera['frame'] == row['frame']
            for phase in ('cull', 'draw'):
                begin, end, elapsed = (camera[phase + suffix] for suffix in ('_begin_us', '_end_us', '_us'))
                assert all(math.isfinite(x) and x >= 0 for x in (begin, end, elapsed))
                assert end >= begin and abs(end - begin - elapsed) <= 2.01
                intervals.append((begin, end))
        intervals.sort()
        assert all(a[1] <= b[0] + .01 for a, b in zip(intervals, intervals[1:])), 'Traversal intervals overlap'
        cull = sum(c['cull_us'] for c in current)
        draw = sum(c['draw_us'] for c in current)
        rendering = int(engine['rendering_us'])
        world = int(costs['world_callback_us']); ui = int(costs['ui_submit_us'])
        begin = int(costs['frame_begin_us']); present = int(costs['frame_present_us'])
        parts = dict(cull=cull, draw_outside_native_callbacks=draw - world - ui,
            viewer_outside_traversals_and_frame_lifecycle=rendering - cull - draw - begin - present)
        assert all(v >= 0 for v in parts.values()), (sample, parts)
        remainder = rendering - world - ui - begin - present
        assert abs(sum(parts.values()) - remainder) < .01
        partitions.append(dict(sample=sample, frame=row['frame'], rendering_us=rendering,
            original_viewer_remainder_us=remainder, cull_us=cull, draw_us=draw, **parts))
    selected = [p for p in partitions if p['frame'] not in frame_cost['excluded_frames']
        and engines[p['sample']]['frame'] == engines[p['sample']]['end_frame']]
    assert len(selected) == frame_cost['ordinary_frames'] >= 240
    total = sum(p['original_viewer_remainder_us'] for p in selected)
    render_total = sum(p['rendering_us'] for p in selected)
    assert total == frame_cost['detailed_render_summary']['viewer_unattributed']['total_us']
    summary = {}
    for name in ('cull', 'draw_outside_native_callbacks', 'viewer_outside_traversals_and_frame_lifecycle'):
        values = sorted(p[name] for p in selected)
        summary[name] = dict(total_us=sum(values), mean_us=statistics.mean(values), median_us=statistics.median(values),
            p90_us=values[int((len(values) - 1) * .9)], share_of_viewer_remainder=sum(values) / total,
            share_of_rendering=sum(values) / render_total)
    return dict(partition_passed=True, measured_frames=256, ordinary_frames=len(selected),
        cameras_per_frame=sorted({r['cameras'] for r in viewers}), camera_rows=len(cameras),
        all_single_threaded=True, all_collection_flags_restored=True, stale_or_overlapping_intervals=0,
        viewer_remainder_total_us=total, summary=summary,
        observer=dict(setup_median_us=statistics.median(r['setup_us'] for r in viewers),
            read_and_restore_median_us=statistics.median(r['read_restore_us'] for r in viewers)),
        limits=['These are CPU wall intervals from the unchanged OSG Renderer; GPU execution time is not measured.',
            'Setup/read/flag restoration run outside the existing rendering interval. OSG statistic publication remains inside it and is not separately timed.',
            'The serial-viewer and non-overlap checks are required for this additive partition.',
            'Draw remainder includes ordinary OSG draw work surrounding the native world and UI callbacks.',
            'Outside-traversal remainder includes viewer bookkeeping, context operations and statistic publication, excluding separately timed frame begin/present.',
            'The diagnostic does not change the production baseline or establish a speedup.'])
