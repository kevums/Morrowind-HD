#!/usr/bin/env python3
"""Audit CLOSED WP1326 probe evidence without promoting the game callback."""
import argparse
import hashlib
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
RUNTIME = ROOT / 'reports/runtime'
NATIVE = ROOT / 'artifacts/diagnostics/wp1326-first-person-probes-v3'


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read(path):
    return json.loads(Path(path).read_bytes())


def pair(row, name):
    values = row[name].split(',')
    assert len(values) == 2 and all(re.fullmatch('[0-9a-f]{8}', v) for v in values), name
    return tuple(int(v, 16) for v in values)


def check_pixels(row):
    scenario = int(row['scenario'])
    main, hand, opaque = (pair(row, n) for n in ('main', 'hand', 'opaque'))
    before, after, ordinary = (pair(row, n) for n in ('before', 'after', 'ordinary'))
    assert main[0] == main[1] and 0 < main[0] < opaque[1] < hand[1] == 0xffffffff
    assert (hand[0] == hand[1]) if scenario == 1 else (main[0] < hand[0] < opaque[1])
    assert (opaque[0] == hand[0]) if scenario in (0, 2) else (opaque[0] == opaque[1])
    assert before == after
    assert (after[0] == after[1]) if scenario == 1 else (after[0] != after[1])
    assert ordinary[0] != after[0]
    if 'ordinary_depth' in row:
        restored = pair(row, 'ordinary_depth')
        assert 0 < restored[0] < main[0]
        assert pair(row, 'retained_opaque') == opaque
    assert all(row[k] == '1' for k in ('color', 'depth', 'restored'))


def closed_run(name, expected_pass):
    directory = RUNTIME / name
    result = read(directory / 'result.json')
    tty = (directory / 'TTY.log').read_text()
    rpc = (directory / 'RPCS3.log').read_text(encoding='utf-8-sig')
    config = (directory / 'effective-config.yml').read_text()
    assert result['passed'] is expected_pass, name
    for flag in ('runtime_stopped', 'original_files_restored', 'probe_files_unchanged', 'static_decoder_observed'):
        assert result[flag], (name, flag)
    assert not result['timed_out'] and not result['faults']
    assert result['config_sha256_before'] == result['config_sha256_after']
    assert result['config_sha256_before'] == sha(directory / 'pretest-backup/config.yml')
    assert sha(directory / 'TTY.log') == result['tty_sha256']
    assert sha(directory / 'RPCS3.log') == result['rpc_sha256']
    assert 'PPU Decoder: Interpreter (static)' in rpc
    assert not re.search(r'CELL_ENOMEM|PPU Trap!|Emulation has been frozen|Access violation|Fatal error:', rpc)
    rows = [dict(re.findall(r'(\w+)=([^ \r\n]+)', line)) for line in tty.splitlines()
            if line.startswith('OPENMW_PS3_WP1326_DEPTH_RESULT ')]
    assert rows == result['rows'], name
    profile = result['profile']
    assert tty.count(f'OPENMW_PS3_WP1326_PROBE_BEGIN profile={profile}') == 1
    if expected_pass:
        views = 1 if profile == 0 else 2
        assert [(int(r['scenario']), int(r['eye'])) for r in rows] == [(s, e) for s in range(4) for e in range(views)]
        assert tty.count('OPENMW_PS3_WP1326_PROBE_END passed=1 stage=depth_targets') == 1
        assert 'OPENMW_PS3_WP1326_DEPTH_FAIL' not in tty
        assert '_sys_process_exit(status=0,' in rpc and result['guest_exited_zero']
        assert result['complete'] and result['pixels_passed']
        assert '  Read Depth Buffer: true' in config and result['read_depth_buffer']
        expected_size, expected_bytes = {0: ('1280x720', '7372800'), 2: ('1280x720', '11059200'),
                                         4: ('960x1080', '12441600')}[profile]
        for row in rows:
            assert row['size'] == expected_size and row['bytes'] == expected_bytes
            check_pixels(row)
        for scenario in range(4):
            if views == 2:
                assert pair(rows[scenario*2], 'opaque') != pair(rows[scenario*2+1], 'opaque')
    else:
        assert 'OPENMW_PS3_WP1326_PROBE_END passed=0 stage=depth_targets' in tty
        assert '_sys_process_exit(status=2,' in rpc and not result['guest_exited_zero']
    return dict(path=str(directory.relative_to(ROOT)), result_sha256=sha(directory/'result.json'),
                tty_sha256=sha(directory/'TTY.log'), rpc_sha256=sha(directory/'RPCS3.log'),
                eboot_sha256=result['eboot_sha256'], sfo_sha256=result['sfo_sha256'],
                config_sha256=sha(directory/'effective-config.yml'), profile=profile,
                rows=len(rows), pixel_rows=rows, expected_pass=expected_pass, checked=True), result, config


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    verified = {}

    def verify(path, expected):
        assert sha(path) == expected, str(path)
        verified[str(path)] = expected

    native = read(NATIVE/'candidate-identity.json')
    final = read(NATIVE/'finalized-identity.json')
    assert native['passed'] and native['inputs_unchanged'] and not native['changed_inputs']
    assert final['passed'] and final['protected_originals_verified'] == 39
    verify(NATIVE/'candidate-identity.json', final['native_identity_sha256'])
    verify(native['source_manifest'], native['source_manifest_sha256'])
    source_manifest = read(native['source_manifest'])
    for group in ('source_sha256', 'auxiliary_sha256'):
        for name, expected in source_manifest[group].items():
            verify(ROOT/name, expected)
    for name, expected in native['expected_source_and_dependency_sha256'].items():
        verify(Path(name), expected)
    for unit in native['units']:
        verify(unit['candidate_object'], unit['candidate_sha256'])
        verify(unit['candidate_object']+'.d', unit['generated_dependencies_sha256'])
        verify(unit['original_object'], unit['original_sha256'])
    # The isolated archive was deleted by the producer; never claim it was
    # rehashed here. Its ordered payload comparison belongs to build time.
    assert native['ordered_archive_payloads_verified']
    restoration = read(NATIVE/'FULL-RESTORATION-RECHECK.json')
    assert len(restoration['files']) == 39 and all(f['passed'] for f in restoration['files'])
    for file in restoration['files']:
        verify(file['path'], file['expected_sha256'])
    assert {p['profile'] for p in final['probes']} == {0, 2, 4}
    for probe, completed in zip(native['probes'], final['probes'], strict=True):
        assert probe['profile'] == completed['profile']
        verify(probe['object'], probe['object_sha256'])
        verify(probe['raw'], probe['raw_sha256'])
        assert probe['raw_sha256'] == completed['raw_sha256']
        for field in ('linked', 'eboot', 'sfo'):
            verify(completed[field], completed[field+'_sha256'])
        profile_dir = Path(probe['raw']).parent
        imports = read(profile_dir/'imports.json')
        assert imports['passed'] and imports['import_count_total'] == 288
        assert 'branches=0' in (profile_dir/'inline-savres.txt').read_text()

    latest_names = ['wp1326-first-person-mono-rpcs3-0004']
    latest_names += [f'wp1326-first-person-mono-rpcs3-{i:04}' for i in range(6, 11)]
    latest_names += ['wp1326-first-person-framepacked-rpcs3-0003', 'wp1326-first-person-sbs-rpcs3-0002']
    latest = []
    for name in latest_names:
        evidence, result, _ = closed_run(name, True)
        completed = next(p for p in final['probes'] if p['profile'] == result['profile'])
        assert result['eboot_sha256'] == completed['eboot_sha256']
        assert result['sfo_sha256'] == completed['sfo_sha256']
        latest.append(evidence)

    failed_copy, copy_result, copy_config = closed_run('wp1326-first-person-mono-rpcs3-0001', False)
    passed_copy, copy_good_result, copy_good_config = closed_run('wp1326-first-person-mono-rpcs3-0002', True)
    assert copy_result['eboot_sha256'] == copy_good_result['eboot_sha256']
    assert copy_config.replace('  Read Depth Buffer: false', '  Read Depth Buffer: true') == copy_good_config
    assert len(copy_result['rows']) == 1 and copy_result['rows'][0]['depth'] == '0'
    failed_restore, restore_result, restore_config = closed_run('wp1326-first-person-mono-rpcs3-0003', False)
    passed_restore, restore_good_result, restore_good_config = closed_run('wp1326-first-person-mono-rpcs3-0005', True)
    assert restore_result['eboot_sha256'] == restore_good_result['eboot_sha256']
    assert restore_config == restore_good_config
    assert len(restore_result['rows']) == 1 and restore_result['rows'][0]['restored'] == '0'

    output = dict(work_package='WP-1326', verification_passed=True, latest_probe_runs=latest,
                  latest_pixel_rows=sum(r['rows'] for r in latest), retained_files_rehashed=len(verified),
                  verified_file_sha256=verified, final_identity_sha256=sha(NATIVE/'finalized-identity.json'),
                  copy_configuration_control=[failed_copy, passed_copy],
                  unresolved_restoration_control=[failed_restore, passed_restore],
                  production_target_promotion_accepted=False, openmw_callback_enabled=False,
                  physical_ps3_evidence=False, frame_rate_evidence=False,
                  limits=['V2 mono restoration failed once and passed unchanged; no causal fix established.',
                          'V3 mono passed six launches; each stereo profile passed one V3 launch.',
                          'Synthetic geometry and two sample locations per eye; no full game hand/weapon evidence.',
                          'Allocation rollback and GPU synchronization on physical PS3 remain untested.',
                          'Original RSX archive payload comparison is producer-time evidence only.'])
    args.output.write_bytes((json.dumps(output, indent=2)+'\n').encode())
    print(f'WP1326_EVIDENCE_AUDIT_PASS files={len(verified)} runs={len(latest)} rows={output["latest_pixel_rows"]} promotion=0')


if __name__ == '__main__':
    main()
