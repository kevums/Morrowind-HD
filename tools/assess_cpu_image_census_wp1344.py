#!/usr/bin/env python3
"""Assess two bounded image inventories from a closed, unchanged nearby fixture."""
import argparse
import json
from pathlib import Path

from assess_additive_particle_fog_wp1319 import records, sha
from assess_unused_cache_wp1340 import ENGINE_PHASES


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--routing-report', type=Path, required=True)
    parser.add_argument('--native-audit', type=Path, required=True)
    parser.add_argument('--native-root', type=Path, required=True)
    parser.add_argument('--stage', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists(): parser.error('Output must be new')
    checked = {}
    def check(path, expected=None):
        p = Path(path).resolve(strict=True); h = sha(p)
        if expected is not None and h != expected: raise RuntimeError('Evidence changed: ' + str(p))
        checked[str(p)] = h
        return p
    def read(path): return json.loads(check(path).read_bytes())
    routing = read(args.routing_report)
    for p, h in routing['checked_files_sha256'].items(): check(p, h)
    audit = read(args.native_audit)
    assert audit['work_package'] == 'WP-1344' and audit['verification_passed'] and audit['diagnostic_only']
    assert audit['protected_originals_unchanged'] == 44 and audit['original_consumers_reproduced_exactly'] == 2
    evidence = Path(routing['candidate'])
    runner = read(evidence / 'wp1310-runner-result.json')
    assert runner['work_package'] == 'WP-1344-NEARBY-TOWN'
    assert all(runner[k] for k in ('runtime_stopped', 'runtime_collected', 'input_state_restored', 'temporary_profile_removed'))
    payload = read(evidence / 'post-run-payload-audit.json')
    assert payload['passed'] and payload['payload_count'] == 410 and payload['owner_count'] == 6
    eboot = check(args.native_root / 'EBOOT.BIN', runner['expected_eboot_sha256'])
    assert [h for p, h in audit['checked_files_sha256'].items() if p.replace('\\', '/').endswith('/' + args.native_root.name + '/EBOOT.BIN')] == [sha(eboot)]
    staged = read(args.stage / 'result.json')
    assert staged['eboot_sha256'] == sha(eboot) and not staged['distant_terrain_enabled'] and not staged['object_paging_enabled']
    assert staged['startup_script_sha256'] == '05b60ee5a2a2d690423c13dd82940e5dddd90f91ba07a32cb64020238f70862f'
    root = Path(__file__).resolve().parents[1]
    old_settings = check(root / 'artifacts/diagnostics/wp1342-rgba-copy-rpcs3-v1/stage/USRDIR/config/openmw/settings.cfg')
    check(args.stage / 'stage/USRDIR/config/openmw/settings.cfg', sha(old_settings))
    text = check(evidence / 'TTY.log').read_text()
    def numeric(tag): return [{k: int(v) for k, v in r.items()} for r in records(text, tag)]
    images = numeric('OPENMW_PS3_WP1344_CPU_IMAGES')
    boundaries = numeric('OPENMW_PS3_WP1344_IMAGE_CENSUS_BOUNDARY')
    metric_counts = numeric('OPENMW_PS3_WP1344_CACHE_METRICS')
    assert len(images) == len(boundaries) == len(metric_counts) == 2
    assert all([r['sample'] for r in rows] == [1, 2] for rows in (images, boundaries, metric_counts))
    assert [r['blocked'] for r in boundaries] == [0, 1]
    largest, metrics = [], []
    for line in text.splitlines():
        for tag, target in [('OPENMW_PS3_WP1344_CPU_IMAGE_LARGEST', largest), ('OPENMW_PS3_WP1344_CACHE_METRIC', metrics)]:
            if not line.startswith(tag + ' '): continue
            fields, name = line.split(' name=', 1)
            row = {k: int(v) for k, v in records(fields, tag)[0].items()}
            target.append(dict(row, name=name))
    for row, boundary, count in zip(images, boundaries, metric_counts):
        assert row['complete'] == 1 and row['truncated'] == row['invalid_spans'] == row['allocator_bytes_claimed'] == 0
        assert row['entries'] == row['non_images'] + row['unique_images'] + row['duplicate_images']
        assert row['unique_images'] == row['one_ref_images'] + row['multi_ref_images']
        assert 0 < row['union_bytes'] <= row['logical_bytes'] and row['union_spans'] <= row['unique_images'] - row['empty_images']
        assert boundary['policy_changed'] == 0
        assert boundary['observer_allocated_delta'] == boundary['allocated_after'] - boundary['allocated_before']
        top = [r for r in largest if r['sample'] == row['sample']]
        assert 0 < len(top) <= 8 and [r['rank'] for r in top] == list(range(1, len(top) + 1))
        assert [r['bytes'] for r in top] == sorted([r['bytes'] for r in top], reverse=True)
        assert sum(r['bytes'] for r in top) <= row['logical_bytes']
        values = {r['name']: r['value'] for r in metrics if r['sample'] == row['sample']}
        assert count['complete'] == 1 and count['count'] == len(values) <= 64
        assert values['Image Count'] == row['entries']
    engines = [{k: float(v) if k == 'simulation_seconds' else int(v) for k, v in r.items()}
        for r in records(text, 'OPENMW_PS3_WP1335_ENGINE_PHASE')]
    assert len(engines) == 256 and [r['sample'] for r in engines] == list(range(1, 257))
    assert all(r['monotonic'] == 1 and r['caught_exception'] == 0 and sum(r[p + '_us'] for p in ENGINE_PHASES) == r['total_us'] for r in engines)
    accepted = routing['sampled_callback_routing_passed']
    report = dict(work_package='WP-1344', diagnostic_runtime_accepted=accepted, image_inventories=images,
        image_census_boundaries=boundaries, largest_images=largest, cache_metrics=metrics, metric_counts=metric_counts,
        engine_timing_records=len(engines), scene_checks=routing['checks'], nonempty_hand_rows=routing['nonempty_hand_rows'],
        production_baseline='WP-1342', production_baseline_promoted=False, hardware_package='WP1343 v2.38',
        physical_ps3_evidence=False, hardware_fps_claimed=False,
        interpretation_limits=['ImageManager cache only; generated maps, other image owners and non-image allocations are outside this inventory.',
            'Logical pixel address spans include mipmaps and merge aliases; they do not measure allocator overhead or allocation capacity.',
            'Multiple strong references do not identify which owners retain an image.',
            'Stats gathering is observational but has temporary allocation and execution cost, reported separately.'],
        checked_files_sha256=checked)
    args.output.write_bytes((json.dumps(report, indent=2) + '\n').encode())
    print(json.dumps(dict(accepted=accepted, image_inventories=images, boundaries=boundaries)))
    if not accepted: raise SystemExit(1)


if __name__ == '__main__':
    main()
