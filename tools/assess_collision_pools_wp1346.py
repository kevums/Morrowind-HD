#!/usr/bin/env python3
"""Verify native pool savings against the identical WP1345 startup/scene fixture."""
import argparse
import json
import statistics
from pathlib import Path, PurePosixPath

from assess_additive_particle_fog_wp1319 import records, sha
from assess_startup_memory_wp1345 import CHECKPOINTS, PROBE, PROBE_SHA
from assess_unused_cache_wp1340 import ENGINE_PHASES
from compare_live_cache_town_wp1314 import load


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
    assert routing['expected_payload_count'] == 411
    for p, h in routing['checked_files_sha256'].items(): check(p, h)
    base_evidence = root / 'reports/runtime/wp1345-startup-memory-rpcs3-0001'
    assert Path(routing['baseline']) == base_evidence
    previous = read(root / 'reports/renderer/wp1345-startup-memory-assessment.json')
    assert previous['diagnostic_runtime_accepted'] and previous['unchanged_baseline_payloads'] == 410
    for p, h in previous['checked_files_sha256'].items(): check(p, h)
    native_audit = read(args.native_audit)
    assert native_audit['work_package'] == 'WP-1346' and native_audit['verification_passed']
    assert native_audit['protected_originals_unchanged'] == 44 and native_audit['reused_native_objects'] == 33
    native = read(args.native_root / 'candidate-identity.json')
    assert native['production_candidate'] and native['source_restored'] and not native['allocation_wrappers_linked']
    assert [h for p, h in native_audit['checked_files_sha256'].items()
        if p.endswith('/' + args.native_root.name + '/candidate-identity.json')] == [sha(args.native_root / 'candidate-identity.json')]
    eboot = check(args.native_root / 'EBOOT.BIN')
    assert [h for p, h in native_audit['checked_files_sha256'].items() if p.endswith('/' + args.native_root.name + '/EBOOT.BIN')] == [sha(eboot)]
    stage = read(args.stage / 'result.json')
    assert stage['work_package'] == 'WP-1346-NEARBY-TOWN' and stage['eboot_sha256'] == sha(eboot)
    assert stage['startup_memory_probe_enabled'] and stage['startup_memory_probe_sha256'] == PROBE_SHA
    assert stage['unchanged_baseline_payloads'] == 409 and not stage['production_eboot_unchanged']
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
    before_payloads = payloads(root / 'artifacts/diagnostics/wp1345-startup-memory-rpcs3-v1')
    current = payloads(args.stage)
    assert len(before_payloads) == len(current) == 411
    assert current == dict(before_payloads, **{'USRDIR/EBOOT.BIN': sha(eboot)}) and current[PROBE] == PROBE_SHA
    check(args.stage / 'PAYLOAD-SHA256SUMS', stage['payload_manifest_sha256'])
    evidence = Path(routing['candidate'])
    closed = read(evidence / 'post-run-payload-audit.json')
    assert closed['passed'] and closed['payload_count'] == 411 and closed['owner_count'] == 6
    run = load(evidence)
    assert run['runner']['work_package'] == 'WP-1346-NEARBY-TOWN' and run['runtime']['eboot_sha256'] == sha(eboot)
    assert all(run['runner'][k] for k in ('runtime_stopped', 'runtime_collected', 'input_state_restored', 'temporary_profile_removed'))
    text = check(evidence / 'TTY.log').read_text()
    rows = records(text, 'OPENMW_PS3_WP1346_COLLISION_POOLS')
    assert len(rows) == 1
    pool = {k: int(v) for k, v in rows[0].items()}
    assert pool['schema'] == pool['dynamic_contacts'] == 1
    assert pool['manifold_entries'] == pool['algorithm_entries'] == 512
    assert pool['default_manifold_entries'] == pool['default_algorithm_entries'] == 4096
    assert (pool['manifold_element'], pool['algorithm_element']) == (1568, 192)
    assert pool['pool_bytes'] == 512 * (pool['manifold_element'] + pool['algorithm_element']) == 901120
    assert pool['avoided_preallocation_bytes'] == 7 * pool['pool_bytes'] == 6307840
    points = records(text, 'OPENMW_PS3_CONTENT_MEMORY')
    assert [r['checkpoint'] for r in points] == list(CHECKPOINTS)
    assert [(r['checkpoint'], r['detail']) for r in points] == [(r['checkpoint'], r['detail']) for r in previous['startup_checkpoints']]
    converted = []
    for row in points:
        value = {k: v if k in ('checkpoint', 'detail') else int(v) for k, v in row.items()}
        assert value['schema'] == 1 and value['result'] == 0
        assert value['total'] == previous['startup_checkpoints'][0]['total']
        assert 0 <= value['available'] <= value['total'] and value['used'] == value['total'] - value['available']
        converted.append(value)
    def physics_change(points):
        return next(r['used'] for r in points if r['checkpoint'] == 'physics_complete') - next(r['used'] for r in points if r['checkpoint'] == 'world_init_begin')
    before_physics = physics_change(previous['startup_checkpoints'])
    after_physics = physics_change(converted)
    saved_kernel = before_physics - after_physics
    # Kernel measurements are region-granular and can absorb existing free heap.
    # Allow two 128 KiB regions, while requiring the measured large saving.
    memory_improved = 0 <= after_physics and saved_kernel >= pool['avoided_preallocation_bytes'] - 2 * 131072
    engines = records(text, 'OPENMW_PS3_WP1335_ENGINE_PHASE')
    assert len(engines) == 256 and [int(r['sample']) for r in engines] == list(range(1, 257))
    assert all(int(r['monotonic']) == 1 and int(r['caught_exception']) == 0
        and sum(int(r[p + '_us']) for p in ENGINE_PHASES) == int(r['total_us']) for r in engines)
    before_engines = records(check(base_evidence / 'TTY.log').read_text(), 'OPENMW_PS3_WP1335_ENGINE_PHASE')
    assert len(before_engines) == 256
    timing = {label: {p: statistics.median(int(r[p + '_us']) for r in values)
        for p in (*ENGINE_PHASES, 'total')}
        for label, values in (('baseline', before_engines), ('candidate', engines))}
    accepted = routing['sampled_callback_routing_passed'] and memory_improved
    result = dict(work_package='WP-1346', candidate_runtime_accepted=accepted, native_pool=pool,
        baseline_physics_kernel_bytes=before_physics, candidate_physics_kernel_bytes=after_physics,
        physics_kernel_bytes_saved=saved_kernel, memory_improvement_passed=memory_improved,
        startup_checkpoints=converted, engine_timing_records=256, nonempty_hand_rows=routing['nonempty_hand_rows'],
        engine_phase_median_us=timing,
        elapsed_seconds=run['runtime']['elapsed_seconds'], fatal_lines=run['runtime']['fatal_lines'], enomem_lines=run['runtime']['cell_enomem_lines'],
        residency=run['residency'], baseline_residency=previous['residency'],
        production_baseline_promoted=False, visual_review_required=True, full_nearby_parity_proven=False,
        physical_ps3_evidence=False, hardware_fps_gain_claimed=False, hardware_package_promoted=False,
        interpretation_limits=['Initial pool bytes decrease; dynamic collision capacity and dispatcher flags are unchanged.',
            'Startup kernel differences are region-granular, not exact allocator overhead measurements.',
            'Timing medians describe these emulator samples; scene residency and actor activity may differ.',
            'Scene acceptance and host collision overflow evidence do not prove physical FPS or full nearby completeness.'],
        checked_files_sha256=checked)
    args.output.write_bytes((json.dumps(result, indent=2) + '\n').encode())
    print(json.dumps(dict(accepted=accepted, pool=pool, physics_kernel_bytes_saved=saved_kernel, residency=run['residency'])))
    if not accepted: raise SystemExit(1)


if __name__ == '__main__':
    main()
