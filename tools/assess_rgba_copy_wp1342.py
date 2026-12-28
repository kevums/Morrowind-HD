#!/usr/bin/env python3
"""Assess the actual global-map copy and allocation outcome in closed native evidence."""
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
        p = Path(path).resolve(strict=True)
        h = sha(p)
        if expected is not None and h != expected: raise RuntimeError('Evidence changed: ' + str(p))
        checked[str(p)] = h
        return p
    def read(path): return json.loads(check(path).read_bytes())
    routing = read(args.routing_report)
    for p, h in routing['checked_files_sha256'].items(): check(p, h)
    audit = read(args.native_audit)
    assert audit['work_package'] == 'WP-1342' and audit['verification_passed']
    assert audit['original_global_map_reproduced_exactly'] and audit['protected_originals_unchanged'] == 42
    evidence = Path(routing['candidate'])
    runner = read(evidence / 'wp1310-runner-result.json')
    assert runner['work_package'] == 'WP-1342-NEARBY-TOWN'
    assert all(runner[k] for k in ('runtime_stopped', 'runtime_collected', 'input_state_restored', 'temporary_profile_removed'))
    payload = read(evidence / 'post-run-payload-audit.json')
    assert payload['passed'] and payload['payload_count'] == 410 and payload['owner_count'] == 6
    check(args.native_root / 'EBOOT.BIN', runner['expected_eboot_sha256'])
    candidate_hashes = [h for p, h in audit['checked_files_sha256'].items()
        if p.replace('\\', '/').endswith('/' + args.native_root.name + '/EBOOT.BIN')]
    assert candidate_hashes == [runner['expected_eboot_sha256']]
    staged = read(args.stage / 'result.json')
    assert staged['eboot_sha256'] == runner['expected_eboot_sha256']
    assert not staged['distant_terrain_enabled'] and not staged['object_paging_enabled']
    assert staged['startup_script_sha256'] == '05b60ee5a2a2d690423c13dd82940e5dddd90f91ba07a32cb64020238f70862f'
    root = Path(__file__).resolve().parents[1]
    old_settings = check(root / 'artifacts/diagnostics/wp1339-uniform-query-rpcs3-v1/stage/USRDIR/config/openmw/settings.cfg')
    check(args.stage / 'stage/USRDIR/config/openmw/settings.cfg', sha(old_settings))
    tty = check(evidence / 'TTY.log').read_text()
    rpc = check(evidence / 'RPCS3.log').read_text()
    copies = [{k: int(v) for k, v in r.items()} for r in records(tty, 'OPENMW_PS3_WP1342_GLOBAL_MAP_COPY')]
    assert copies and len(copies) <= 8 and [r['ordinal'] for r in copies] == list(range(1, len(copies) + 1))
    for row in copies:
        assert row['schema'] == 1 and row['terrain_frames'] < 16 and row['direct'] in (0, 1)
        if row['direct']:
            assert row['src_format'] == row['dst_format'] == 6408  # GL_RGBA
            assert row['src_type'] == row['dst_type'] == 5121  # GL_UNSIGNED_BYTE
            assert row['src_depth'] == row['dst_depth'] == 1
            assert 0 <= row['offset_x'] <= row['dst_width'] - row['src_width']
            assert 0 <= row['offset_y'] <= row['dst_height'] - row['src_height']
            assert row['src_stride'] >= row['src_width'] * 4 and row['dst_stride'] >= row['dst_width'] * 4
    large = [r for r in copies if r['src_width'] * r['src_height'] * 4 >= 1024 * 1024]
    pending, following = [], []
    for line in tty.splitlines():
        if line.startswith('OPENMW_PS3_WP1342_GLOBAL_MAP_COPY '):
            pending.append(int(records(line, 'OPENMW_PS3_WP1342_GLOBAL_MAP_COPY')[0]['ordinal']))
        elif pending and line.startswith('OPENMW_PS3_WP1335_ENGINE_PHASE '):
            r = records(line, 'OPENMW_PS3_WP1335_ENGINE_PHASE')[0]
            following.append(dict(sample=int(r['sample']), frame=int(r['frame']), update_us=int(r['update_us']),
                preceding_copy_ordinals=pending))
            pending = []
    engines = [{k: float(v) if k == 'simulation_seconds' else int(v) for k, v in r.items()}
        for r in records(tty, 'OPENMW_PS3_WP1335_ENGINE_PHASE')]
    assert len(engines) == 256 and [r['sample'] for r in engines] == list(range(1, 257))
    assert all(r['monotonic'] == 1 and r['caught_exception'] == 0 and
        sum(r[p + '_us'] for p in ENGINE_PHASES) == r['total_us'] for r in engines)
    baseline_tty = check(root / 'reports/runtime/wp1339-uniform-query-rpcs3-0001/TTY.log').read_text()
    old_sample3 = next(r for r in records(baseline_tty, 'OPENMW_PS3_WP1335_ENGINE_PHASE') if r['sample'] == '3')
    allocator_regions = [line for line in rpc.splitlines() if 'sys_mmapper_allocate_shared_memory(' in line
        and 'size=0x4e0000,' in line]
    accepted = routing['sampled_callback_routing_passed'] and bool(large) and all(r['direct'] for r in large) \
        and not allocator_regions
    report = dict(work_package='WP-1342', candidate_runtime_accepted=accepted,
        global_map_caller_observed=True, copy_records=copies, large_copy_records=large,
        large_copy_direct=bool(large) and all(r['direct'] for r in large),
        trace_limit_reached=len(copies) == 8, former_kernel_region_requests=allocator_regions,
        avoided_glu_intermediate_bytes=sum(r['src_width'] * r['src_height'] * 16 for r in large if r['direct']),
        following_engine_records=following, engine_record_count=len(engines), engine_phase_partitions_valid=True,
        baseline_sample3_update_us=int(old_sample3['update_us']),
        engine_association='Next completed engine record in TTY order, not equality of RSX/OSG frame counters',
        same_scene_settings=True, scene_checks=routing['checks'], nonempty_hand_rows=routing['nonempty_hand_rows'],
        physical_ps3_fps_proven=False, full_nearby_parity_proven=False, hardware_package_promoted=False,
        checked_files_sha256=checked)
    args.output.write_bytes((json.dumps(report, indent=2) + '\n').encode())
    print('WP1342_MAP_COPY_ASSESSMENT accepted=' + str(accepted) + ' copies=' + str(len(copies))
        + ' large=' + str(len(large)) + ' former_regions=' + str(len(allocator_regions)))


if __name__ == '__main__':
    main()
