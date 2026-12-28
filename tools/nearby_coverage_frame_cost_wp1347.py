"""Reconstruct exclusive CPU render partitions from the existing native scopes."""
import statistics

from assess_additive_particle_fog_wp1319 import records
from assess_unused_cache_wp1340 import ENGINE_PHASES

LEAF_PHASES = ('entry', 'state_enter', 'route', 'geometry', 'bindings', 'raster',
    'lighting', 'view', 'indices', 'draw_prepare', 'sink_emit', 'state_exit')
WORK_PHASES = ('world_callback', 'shader_dispatch', 'resource_emit', 'geometry_ensure', 'texture_ensure',
    'ui_submit', 'frame_begin', 'frame_present', 'flip_wait', 'idle_wait', 'cadence', 'hand_targets')


def analyze(text, scenes, extra_excluded=()):
    def numeric(marker):
        return [{k: float(v) if k == 'simulation_seconds' else int(v) for k, v in row.items()}
            for row in records(text, marker)]
    engines = numeric('OPENMW_PS3_WP1335_ENGINE_PHASE')
    work = numeric('OPENMW_PS3_WP1336_RENDER_WORK')
    leaves = numeric('OPENMW_PS3_WP1338_LEAF_PHASES')
    assert len(engines) == len(work) == len(leaves) == 256
    assert [r['sample'] for r in engines] == list(range(1, 257))
    assert len({r['frame'] for r in engines}) == len({r['osg_frame'] for r in leaves}) == 256
    assert [r['osg_frame'] for r in leaves] == [r['frame'] for r in engines]
    by_frame = {r['osg_frame']: r for r in leaves}
    assert set(by_frame) == {r['frame'] for r in engines}
    partitions = []
    for engine, row in zip(engines, work):
        assert engine['monotonic'] == 1 and engine['caught_exception'] == 0
        assert sum(engine[k + '_us'] for k in ENGINE_PHASES) == engine['total_us']
        assert row['sample'] == engine['sample'] and row['frame'] == engine['frame']
        assert row['valid'] == 1 and row['active_scopes'] == 0 and row['world_callback_calls'] == 1
        assert all(row[k + '_us'] >= 0 and row[k + '_calls'] >= 0 for k in WORK_PHASES)
        leaf = by_frame[engine['frame']]
        assert leaf['schema'] == leaf['valid'] == 1 and leaf['active'] == 0
        assert leaf['leaves'] == leaf['entry_entries'] and leaf['leaves'] > 0
        assert all(leaf[k + '_us'] >= 0 and leaf[k + '_entries'] > 0 for k in LEAF_PHASES)
        assert sum(leaf[k + '_us'] for k in LEAF_PHASES) == leaf['total_us']
        assert leaf['sink_emit_entries'] >= row['shader_dispatch_calls']
        detail = {k: row[k + '_us'] for k in ('geometry_ensure', 'texture_ensure', 'hand_targets',
            'ui_submit', 'flip_wait', 'idle_wait', 'cadence')}
        detail.update({k: leaf[k + '_us'] for k in LEAF_PHASES if k != 'sink_emit'})
        detail.update(
            shader_route=row['shader_dispatch_us'] - row['resource_emit_us'],
            resource_other=row['resource_emit_us'] - row['geometry_ensure_us'] - row['texture_ensure_us'],
            frame_begin_other=row['frame_begin_us'] - row['flip_wait_us'],
            frame_present_other=row['frame_present_us'] - row['cadence_us'] - row['idle_wait_us'],
            viewer_unattributed=engine['rendering_us'] - row['world_callback_us'] - row['ui_submit_us']
                - row['frame_begin_us'] - row['frame_present_us'],
            sink_wrapper=leaf['sink_emit_us'] - row['shader_dispatch_us'],
            world_outside_leaves=row['world_callback_us'] - leaf['total_us'] - row['hand_targets_us'])
        assert all(v >= 0 for v in detail.values()), (engine['frame'], detail)
        assert sum(detail.values()) == engine['rendering_us']
        partitions.append(detail)
    captured = {int(r['frame']) for marker in ('OPENMW_PS3_WP1298_NEARBY_READBACK',
        'OPENMW_PS3_WP1324_LATE_READBACK') for r in records(text, marker) if r['captured'] == '1'}
    assert len(captured) == 4
    excluded = captured | set(extra_excluded)
    selected = [i for i, row in enumerate(engines) if row['frame'] == row['end_frame'] and row['frame'] not in excluded]
    assert len(selected) >= 240
    total = sum(engines[i]['rendering_us'] for i in selected)
    summary = {key: dict(total_us=sum(partitions[i][key] for i in selected),
        share=sum(partitions[i][key] for i in selected) / total,
        median_us=statistics.median(partitions[i][key] for i in selected)) for key in partitions[0]}
    per_entry = {key: dict(entries=sum(leaves[i][key + '_entries'] for i in selected),
        total_us=sum(leaves[i][key + '_us'] for i in selected)) for key in LEAF_PHASES}
    for value in per_entry.values(): value['mean_us_per_entry'] = value['total_us'] / value['entries']
    for scene in scenes:
        leaf = by_frame[int(scene['osg_frame'])]
        assert leaf['leaves'] == int(scene['leaves'])
        assert scene['left'] == scene['right'] == '0' and scene['key_overflow'] == '0'
        assert int(scene['unique_fingerprints']) + int(scene['repeat_fingerprints']) == int(scene['emitted'])
    def extent(key): return [min(int(r[key]) for r in scenes), max(int(r[key]) for r in scenes)]
    return dict(timing_partitions_passed=True, measured_frames=256, ordinary_frames=len(selected),
        excluded_frames=sorted(excluded), detailed_render_summary=summary, leaf_cost_per_entry=per_entry,
        ordinary_engine_phase_median_us={k: statistics.median(engines[i][k + '_us'] for i in selected)
            for k in (*ENGINE_PHASES, 'total')},
        sampled_main_passes=len(scenes), draw_ranges={k: extent(k) for k in ('submitted', 'source_triangles',
            'unique_fingerprints', 'repeat_fingerprints', 'terrain_base', 'terrain_blend', 'water', 'sky', 'other')},
        sampled_mono_routing=True, fingerprint_capacity_complete=True,
        limits=['CPU wall measurements include interpreter, scheduler and instrumentation overhead; GPU execution time is not measured.',
            'Inclusive scope measurements are subtracted according to source nesting before shares are calculated.',
            'Per-entry time is averaged over matching scope entries, not unique game objects.',
            'Repeated fingerprints identify investigation candidates and do not prove redundant draws.',
            'Few repeated fingerprints do not exclude overdraw, occlusion waste or missing objects.',
            'These sampled emulator timings do not establish sustained or physical PS3 FPS.'])
