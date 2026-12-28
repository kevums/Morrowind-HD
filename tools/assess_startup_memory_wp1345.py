#!/usr/bin/env python3
"""Assess the existing content-memory probe with all production payloads unchanged."""
import argparse
import json
from pathlib import Path, PurePosixPath

from assess_additive_particle_fog_wp1319 import records, sha
from assess_unused_cache_wp1340 import ENGINE_PHASES
from compare_live_cache_town_wp1314 import load

EBOOT = '44719b49f9d71ac5ee2fe24e2b8d5f5e4a8c673ce8333224d27be84c33dbd8a1'
PROBE = 'USRDIR/openmw/wp810-content-memory.enabled'
PROBE_SHA = '4cc8b821b3e2677a464ce11b8c5a0850e5c1f3f360bbe39cc168d5a8ed1a0c9b'
CHECKPOINTS = ('load_data_begin', 'content_loaded', 'content_loaded', 'content_loaded', 'content_loaded',
    'content_files_complete', 'groundcover_complete', 'lua_content_complete', 'globals_complete',
    'store_setup_complete', 'store_validation_complete', 'player_record_complete', 'load_data_complete',
    'world_init_begin', 'physics_complete', 'navigator_complete', 'rendering_manager_complete',
    'common_assets_complete', 'weather_complete')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--routing-report', type=Path, required=True)
    parser.add_argument('--native-audit', type=Path, required=True)
    parser.add_argument('--stage', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists(): parser.error('Output must be new')
    root = Path(__file__).resolve().parents[1]
    checked = {}
    def check(path, expected=None):
        p = Path(path).resolve(strict=True)
        h = sha(p)
        if expected is not None and h != expected: raise RuntimeError('Evidence changed: ' + str(p))
        checked[str(p)] = h
        return p
    def read(path): return json.loads(check(path).read_bytes())
    routing = read(args.routing_report)
    for p, h in routing['checked_files_sha256'].items(): check(p, h)
    assert routing['expected_payload_count'] == 411
    audit = read(args.native_audit)
    assert audit['work_package'] == 'WP-1342' and audit['verification_passed'] and audit['protected_originals_unchanged'] == 42
    assert EBOOT in [h for p, h in audit['checked_files_sha256'].items() if p.endswith('/EBOOT.BIN')]
    native = root / 'artifacts/diagnostics/wp1342-rgba-copy-nativepack-v1'
    check(native / 'EBOOT.BIN', EBOOT)
    check(native / 'candidate-identity.json', '25354b49e87fc550e476732d83a886967d6f82d5634f74bd647edede5a63fb84')
    stage = read(args.stage / 'result.json')
    assert stage['work_package'] == 'WP-1345-NEARBY-TOWN' and stage['production_eboot_unchanged']
    assert stage['eboot_sha256'] == EBOOT and stage['startup_memory_probe_enabled']
    assert stage['startup_memory_probe_payload'] == PROBE and stage['startup_memory_probe_sha256'] == PROBE_SHA
    assert not stage['distant_terrain_enabled'] and not stage['object_paging_enabled']
    def payloads(directory):
        values = {}
        for line in check(directory / 'PAYLOAD-SHA256SUMS').read_text().splitlines():
            h, name = line.split('  ./', 1)
            path = PurePosixPath(name)
            assert len(h) == 64 and all(c in '0123456789abcdef' for c in h)
            assert not path.is_absolute() and '..' not in path.parts and name not in values
            p = (directory / 'stage' / path).resolve(strict=True)
            assert p.is_relative_to((directory / 'stage').resolve())
            check(p, h)
            values[name] = h
        return values
    baseline = payloads(root / 'artifacts/diagnostics/wp1342-rgba-copy-rpcs3-v1')
    current = payloads(args.stage)
    assert len(baseline) == 410 and current == dict(baseline, **{PROBE: PROBE_SHA})
    assert (args.stage / 'stage' / PROBE).read_bytes() == b'WP1345\n'
    check(args.stage / 'PAYLOAD-SHA256SUMS', stage['payload_manifest_sha256'])
    evidence = Path(routing['candidate'])
    closed = read(evidence / 'post-run-payload-audit.json')
    assert closed['passed'] and closed['payload_count'] == 411 and closed['owner_count'] == 6
    run = load(evidence)
    assert run['runner']['work_package'] == 'WP-1345-NEARBY-TOWN'
    assert all(run['runner'][k] for k in ('runtime_collected', 'runtime_stopped', 'input_state_restored', 'temporary_profile_removed'))
    text = check(evidence / 'TTY.log').read_text()
    points = records(text, 'OPENMW_PS3_CONTENT_MEMORY')
    assert [r['checkpoint'] for r in points] == list(CHECKPOINTS)
    assert [r['detail'] for r in points if r['checkpoint'] == 'content_loaded'] == ['builtin.omwscripts', 'Morrowind.esm', 'Tribunal.esm', 'Bloodmoon.esm']
    converted = []
    for row in points:
        value = {k: v if k in ('checkpoint', 'detail') else int(v) for k, v in row.items()}
        assert value['schema'] == 1 and value['result'] == 0 and value['total'] > 0
        assert 0 <= value['available'] <= value['total'] and value['used'] == value['total'] - value['available']
        assert not converted or value['total'] == converted[0]['total']
        converted.append(value)
    deltas = [dict(before=a['checkpoint'], after=b['checkpoint'], detail=b['detail'],
        used_bytes_change=b['used'] - a['used']) for a, b in zip(converted, converted[1:])]
    engines = records(text, 'OPENMW_PS3_WP1335_ENGINE_PHASE')
    assert len(engines) == 256 and [int(r['sample']) for r in engines] == list(range(1, 257))
    assert all(int(r['monotonic']) == 1 and int(r['caught_exception']) == 0
        and sum(int(r[p + '_us']) for p in ENGINE_PHASES) == int(r['total_us']) for r in engines)
    accepted = routing['sampled_callback_routing_passed']
    report = dict(work_package='WP-1345', diagnostic_runtime_accepted=accepted,
        production_eboot_unchanged=True, unchanged_baseline_payloads=410, added_probe_payloads=1,
        startup_checkpoints=converted, consecutive_kernel_usage_changes=deltas,
        elapsed_seconds=run['runtime']['elapsed_seconds'], fatal_lines=run['runtime']['fatal_lines'],
        enomem_lines=run['runtime']['cell_enomem_lines'], engine_timing_records=len(engines),
        nonempty_hand_rows=routing['nonempty_hand_rows'], residency=run['residency'],
        production_baseline='WP-1342', production_baseline_promoted=False, hardware_package='WP1343 v2.38',
        physical_ps3_evidence=False, hardware_fps_claimed=False,
        interpretation_limits=['Kernel available memory, not individual allocation sizes or ownership.',
            'Content loading overlaps loading-screen work; a checkpoint difference alone is not an exclusive allocation attribution.',
            'The first checkpoint follows earlier engine/UI initialization; earlier memory is outside these deltas.',
            'No resource lifetime, quality, memory floor, game content or gameplay changes.'],
        checked_files_sha256=checked)
    args.output.write_bytes((json.dumps(report, indent=2) + '\n').encode())
    print(json.dumps(dict(accepted=accepted, checkpoints=len(converted), kernel_changes=deltas)))
    if not accepted: raise SystemExit(1)


if __name__ == '__main__':
    main()
