"""Validate serial rig-work intervals and partition the CLOSED cull measurements."""
import statistics
from assess_additive_particle_fog_wp1319 import records

PHASES = ('prelude', 'bones', 'matrices', 'skin', 'dirty', 'apply', 'cleanup')
COUNTS = ('cull_calls', 'updated', 'cached', 'failed', 'bounds_calls', 'bones',
    'groups', 'vertices', 'normals', 'tangents')


def validate_pair(update, render, engine, cull_us):
    for name, row in [('update', update), ('render', render)]:
        assert row['window'] == name and row['schema'] == row['valid'] == 1
        assert row['sample'] == int(engine['sample'])
        assert row['frame'] == row['end_frame'] == row['traversal'] == int(engine['frame']) == int(engine['end_frame'])
        assert row['active_scopes'] == 0
        assert all(row[k] >= 0 for k in (*COUNTS, 'cull_us', 'bounds_us', *(p + '_us' for p in PHASES)))
        assert sum(row[p + '_us'] for p in PHASES) == row['cull_us']
        assert row['cull_calls'] == row['updated'] + row['cached'] + row['failed']
        assert row['normals'] <= row['vertices'] and row['tangents'] <= row['vertices']
    assert all(update[k] == 0 for k in ('cull_us', *[c for c in COUNTS if c != 'bounds_calls']))
    assert update['bounds_us'] <= int(engine['update_us'])
    assert render['bounds_us'] == render['bounds_calls'] == render['failed'] == 0
    assert 0 <= render['cull_us'] <= cull_us <= int(engine['rendering_us'])
    assert render['cull_calls'] > 0 and render['updated'] > 0 and render['groups'] > 0 and render['vertices'] > 0
    return dict(sample=render['sample'], frame=render['frame'], cull_us=cull_us,
        rendering_us=int(engine['rendering_us']), update_us=int(engine['update_us']),
        rig_cull_us=render['cull_us'], other_cull_us=cull_us - render['cull_us'],
        bounds_us=update['bounds_us'], **{p + '_us': render[p + '_us'] for p in PHASES},
        counts={k: render[k] for k in COUNTS}, update_bounds_calls=update['bounds_calls'])


def analyze_rigs(text, frame_cost):
    rows = [{k: v if k == 'window' else int(v) for k, v in r.items()}
        for r in records(text, 'OPENMW_PS3_WP1352_RIG_WORK')]
    assert len(rows) == 512
    assert [(r['sample'], r['window']) for r in rows] == [(s, w) for s in range(1, 257) for w in ('update', 'render')]
    engines = records(text, 'OPENMW_PS3_WP1335_ENGINE_PHASE')
    assert len(engines) == 256 and [int(r['sample']) for r in engines] == list(range(1, 257))
    culls = {}
    for r in records(text, 'OPENMW_PS3_WP1351_CAMERA_STATS'):
        culls[int(r['sample'])] = culls.get(int(r['sample']), 0) + float(r['cull_us'])
    pairs = [validate_pair(rows[i * 2], rows[i * 2 + 1], e, culls[int(e['sample'])]) for i, e in enumerate(engines)]
    selected = [r for r in pairs if r['frame'] not in frame_cost['excluded_frames']]
    assert len(selected) == frame_cost['ordinary_frames'] >= 240
    def stats(values):
        values = sorted(values)
        return dict(total_us=sum(values), mean_us=statistics.mean(values), median_us=statistics.median(values),
            p90_us=values[int((len(values) - 1) * .9)], minimum_us=values[0], maximum_us=values[-1])
    total_cull = sum(r['cull_us'] for r in selected)
    total_rig = sum(r['rig_cull_us'] for r in selected)
    total_render = sum(r['rendering_us'] for r in selected)
    summary = {}
    for name in ('rig_cull', 'other_cull', *PHASES):
        s = stats(r[name + '_us'] for r in selected)
        s.update(share_of_cull=s['total_us'] / total_cull, share_of_rendering=s['total_us'] / total_render,
            share_of_rig=s['total_us'] / total_rig)
        summary[name] = s
    bounds = stats(r['bounds_us'] for r in selected)
    bounds['share_of_update'] = bounds['total_us'] / sum(r['update_us'] for r in selected)
    counts = {k: dict(total=sum(r['counts'][k] for r in selected),
        minimum=min(r['counts'][k] for r in selected), maximum=max(r['counts'][k] for r in selected)) for k in COUNTS}
    return dict(partition_passed=True, measured_frames=256, ordinary_frames=len(selected), window_rows=len(rows),
        summary=summary, bounds=bounds, counts=counts, cull_total_us=total_cull,
        per_frame=pairs, limits=[
            'CPU wall intervals include observer overhead and host scheduling; no speedup or physical FPS is established.',
            'Skin includes influence-matrix blending, position/normal/tangent transforms and one counter update per influence group.',
            'Matrices includes source/destination lookup, temporary bone-matrix allocation/fill and skin-to-skeleton transform preparation.',
            'Cleanup includes local destructors such as releasing the temporary bone-matrix vector.',
            'Rig scopes exclude their entry/exit bookkeeping, caller state push/pop and generic traversal/bounds/bin setup.',
            'Bounds is observed separately in update traversal; it is not added to cull time.'])
