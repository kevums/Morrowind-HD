#!/usr/bin/env python3
"""Audit CLOSED depth-oracle evidence, keeping failed depth readbacks separate."""
import argparse
import json
from pathlib import Path
import re
import subprocess

from analyze_first_person_probes_wp1326 import ROOT, RUNTIME, closed_run, pair, read, sha

NATIVE = ROOT / 'artifacts/diagnostics/wp1327-readback-audit-v7'
BASE = '77f32c76'
PREFIX = 'OPENMW_PS3_WP1327_'


def markers(tty, suffix):
    return [dict(re.findall(r'(\w+)=([^ \r\n]+)', line)) for line in tty.splitlines()
            if line.startswith(PREFIX + suffix + ' ')]


def one(tty, suffix):
    rows = markers(tty, suffix)
    assert len(rows) == 1, suffix
    return rows[0]


def color_mask(row):
    colors = [v & 0xffffff for v in pair(row, 'color')]
    assert all(v in (0x33cc55, 0x020406) for v in colors), row
    return sum(1 << point for point, value in enumerate(colors) if value == 0x33cc55)


def expected_rows(views, revision):
    # Integer hundredths avoid floating-point equality at the thresholds.
    # Derive visibility from LESS comparisons, independently of the probe masks.
    rows = []
    for scenario in range(4):
        for current_eye in range(views):
            if revision >= 4:
                for step, incoming in enumerate((20, 35)):
                    rows.append((scenario, current_eye, 0, 'before_ordinary', 0,
                                 step, 3 if incoming < 30 else 0))
            for proof_eye in range(current_eye + 1):
                retained = int(proof_eye < current_eye)
                for plane in range(2 if retained else 0, 3):
                    offset = proof_eye * 5
                    if plane == 0:
                        stored = (10 + offset, 10 + offset)
                        incoming_depths = (20, 35, 45) if revision >= 4 else (35, 45, 75)
                    elif plane == 1:
                        stored = (100 if scenario == 1 else 40 + offset, 100)
                        incoming_depths = (35, 45, 75)
                    else:
                        stored = ((40 if scenario in (0, 2) else 50) + offset, 50 + offset)
                        incoming_depths = (35, 45, 75)
                    for step, incoming in enumerate(incoming_depths):
                        mask = sum(1 << point for point, depth in enumerate(stored)
                                   if incoming + offset < depth)
                        rows.append((scenario, proof_eye, retained, 'after_ordinary', plane, step, mask))
    return rows


def check_gpu_rows(rows, views, revision=4):
    expected = expected_rows(views, revision)
    assert len(rows) == len(expected), (len(rows), len(expected))
    for row, contract in zip(rows, expected, strict=True):
        actual = (int(row['scenario']), int(row['eye']), int(row['retained']),
                  row.get('stage', 'after_ordinary'), int(row['plane']), int(row['step']))
        assert actual == contract[:6], (actual, contract)
        assert color_mask(row) == int(row['observed']) == int(row['expected']) == contract[6], row
        assert all(row[key] == '1' for key in ('known_colors', 'passed')), row
        assert row['depth_write'] == '0', row


def check_negative(rows, views):
    assert [int(r['eye']) for r in rows] == list(range(views))
    for row in rows:
        assert row['injected_main_clear'] == row['detected'] == '1', row
        assert row['expected_good_mask'] == '0' and row['bad_mask'] == '3', row
        assert color_mask(row) == 3, row


def check_readback_audits(tty):
    reference = one(tty, 'READBACK_AUDIT')
    assert reference['production_waits_added'] == '0'
    changes = markers(tty, 'READBACK_CHANGED')
    assert int(reference['changed']) == len(changes)
    for row in changes:
        assert row['no_recopy'] == row['no_draw'] == '1'
        assert pair(row, 'label') != pair(row, 'reference')
    stable = one(tty, 'STABLE_COPY_AUDIT')
    mismatches = markers(tty, 'STABLE_COPY_MISMATCH')
    assert int(stable['mismatches']) == len(mismatches) <= 1
    assert stable['source_draws'] == '0'
    for row in mismatches:
        assert row['no_source_write'] == row['no_recopy'] == '1'
        assert pair(row, 'observed') != pair(row, 'expected')
        assert pair(row, 'observed') == pair(row, 'reference'), 'Extra reference changed the result'
        assert 0 < int(row['copy']) == int(stable['copies'])
    return dict(reference=reference, stable=stable, mismatches=mismatches)


def audit_gpu_run(name, final, revision=7):
    directory = RUNTIME / name
    tty = (directory / 'TTY.log').read_text()
    gpu = one(tty, 'GPU_DEPTH_AUDIT')
    readback = check_readback_audits(tty)
    raw_pass = gpu['raw_pixel_checks_passed'] == '1'
    combined = raw_pass and gpu['passed'] == '1' and int(readback['stable']['mismatches']) == 0
    evidence, result, config = closed_run(name, combined)
    assert result['complete'] is combined and result['pixels_passed'] is combined
    assert result['shader_mode'] == 'Async Recompiler with Shader Interpreter'
    assert result['shader_mode_observed'] and result['read_depth_buffer']
    assert not result['write_depth_buffer']
    for line in ('  Read Depth Buffer: true', '  Write Depth Buffer: false',
                 '  Shader Mode: Async Recompiler with Shader Interpreter'):
        assert line in config
    views = 1 if result['profile'] == 0 else 2
    size, allocation = {0: ('1280x720', '7372800'), 2: ('1280x720', '11059200'),
                        4: ('960x1080', '12441600')}[result['profile']]
    assert [(int(r['scenario']), int(r['eye'])) for r in result['rows']] == [
        (s, e) for s in range(4) for e in range(views)]
    ordinary_colors_passed = True
    for row in result['rows']:
        assert row['size'] == size and row['bytes'] == allocation
        assert row['color'] == '1' and pair(row, 'before') == pair(row, 'after')
        if revision >= 4:
            ordinary_colors_passed &= all(v & 0xffffff == 0x994433 for v in pair(row, 'ordinary'))
    completed = next(p for p in final['probes'] if p['profile'] == result['profile'])
    for key in ('eboot_sha256', 'sfo_sha256'):
        assert result[key] == completed[key]
    rows = markers(tty, 'GPU_DEPTH_RESULT')
    check_gpu_rows(rows, views, revision)
    assert int(gpu['checks']) == len(rows)
    bindings = markers(tty, 'RESTORED_BINDING')
    bindings_passed = True
    if revision >= 6:
        assert [(int(r['scenario']), int(r['eye'])) for r in bindings] == [
            (s, e) for s in range(4) for e in range(views)]
        for row, original in zip(bindings, result['rows'], strict=True):
            assert row['depth_write'] == row['explicit_rebind'] == '0'
            assert pair(row, 'before') == pair(original, 'after')
            passed = pair(row, 'before') == pair(row, 'after')
            if revision >= 7:
                passed &= all(v & 0xffffff == 0x994433 for v in pair(row, 'ordinary'))
            assert row['passed'] == str(int(passed))
            bindings_passed &= passed
    negatives = markers(tty, 'GPU_DEPTH_NEGATIVE')
    if revision >= 4:
        check_negative(negatives, views)
        assert int(gpu['negative_controls']) == len(negatives)
    else:
        assert not negatives
    assert gpu['passed'] == str(int(bindings_passed)), 'Aggregate GPU result disagrees with independent checks'
    if not bindings_passed:
        assert not raw_pass and not combined
    if not readback['mismatches']:
        assert int(readback['stable']['copies']) == 4 * views * 32 * 3
    return dict(**evidence, gpu_depth_checked=True, gpu_rows=rows, negative_controls=negatives,
                restored_binding_controls=bindings,
                restored_binding_passed=bindings_passed, aggregate_gpu_passed=gpu['passed'] == '1',
                readback_audit=readback, raw_pixel_checks_passed=raw_pass,
                combined_probe_passed=combined, ordinary_colors_passed=ordinary_colors_passed)


def verify_native(verify):
    native = read(NATIVE / 'candidate-identity.json')
    final = read(NATIVE / 'finalized-identity.json')
    assert native['passed'] and native['inputs_unchanged'] and not native['changed_inputs']
    assert final['passed'] and final['protected_originals_verified'] == 39
    verify(NATIVE / 'candidate-identity.json', final['native_identity_sha256'])
    verify(native['baseline'], native['baseline_sha256'])
    verify(native['source_manifest'], native['source_manifest_sha256'])
    source_manifest = read(native['source_manifest'])
    assert source_manifest['revision'] == 7
    for group in ('source_sha256', 'auxiliary_sha256'):
        for name, expected in source_manifest[group].items():
            verify(ROOT / name, expected)
    for name, expected in native['expected_source_and_dependency_sha256'].items():
        verify(Path(name), expected)
    for unit in native['units']:
        verify(unit['candidate_object'], unit['candidate_sha256'])
        verify(unit['candidate_object'] + '.d', unit['generated_dependencies_sha256'])
        verify(unit['original_object'], unit['original_sha256'])
    # This temporary archive was deleted by the builder after comparison.
    assert native['ordered_archive_payloads_verified']
    restoration = read(NATIVE / 'FULL-RESTORATION-RECHECK.json')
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
            verify(completed[field], completed[field + '_sha256'])
        directory = Path(probe['raw']).parent
        imports = read(directory / 'imports.json')
        assert imports['passed'] and imports['import_count_total'] == 288
        assert 'branches=0' in (directory / 'inline-savres.txt').read_text()
    # Verify the claim that this investigation changed only diagnostic device code.
    for name in source_manifest['source_sha256']:
        original = subprocess.check_output(['git', 'show', f'{BASE}:{name}'], cwd=ROOT).decode()
        current = (ROOT / name).read_text()
        if name.endswith('/RsxRenderDevice.cpp'):
            pattern = r'    bool RsxRenderDevice::runFirstPersonDepthProbe\(\).*?(?=    bool RsxRenderDevice::runNativeWorldBackendProbe\()'
            original, n1 = re.subn(pattern, '', original, flags=re.S)
            current, n2 = re.subn(pattern, '', current, flags=re.S)
            assert n1 == n2 == 1
        assert original == current, f'Production source changed: {name}'
    return final


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    verified = {}

    def verify(path, expected):
        assert sha(path) == expected, str(path)
        verified[str(path)] = expected

    final = verify_native(verify)
    latest = [audit_gpu_run(f'wp1327-depth-gpu-{mode}-0005', final)
              for mode in ('mono', 'framepacked', 'sbs')]
    assert sum(len(r['gpu_rows']) for r in latest) == 244
    assert sum(len(r['negative_controls']) for r in latest) == 5
    assert sum(len(r['restored_binding_controls']) for r in latest) == 20
    # Earlier variants are historical controls, not current-source build claims.
    v3root = NATIVE.with_name('wp1327-readback-audit-v3')
    v3final = read(v3root / 'finalized-identity.json')
    v3 = [audit_gpu_run(f'wp1327-depth-gpu-{mode}-0001', v3final, 3)
          for mode in ('mono', 'framepacked', 'sbs')]
    v4root = NATIVE.with_name('wp1327-readback-audit-v4')
    v4final = read(v4root / 'finalized-identity.json')
    v4 = [audit_gpu_run(f'wp1327-depth-gpu-{mode}-0002', v4final, 4)
          for mode in ('mono', 'framepacked', 'sbs')]
    assert not v4[0]['ordinary_colors_passed'] and all(r['ordinary_colors_passed'] for r in v4[1:])
    v5root = NATIVE.with_name('wp1327-readback-audit-v5')
    v5 = audit_gpu_run('wp1327-depth-gpu-mono-0003', read(v5root / 'finalized-identity.json'), 5)
    assert not v5['ordinary_colors_passed']
    v6root = NATIVE.with_name('wp1327-readback-audit-v6')
    v6 = audit_gpu_run('wp1327-depth-gpu-mono-0004', read(v6root / 'finalized-identity.json'), 6)
    assert not v6['ordinary_colors_passed']
    failed_configuration_controls = []
    for name in ('wp1327-depth-gpu-mono-legacy-0001', 'wp1327-depth-gpu-mono-color-read-0001'):
        evidence, result, config = closed_run(name, False)
        assert result['eboot_sha256'] == v5['eboot_sha256']
        evidence['gpu_audit'] = one((RUNTIME / name / 'TTY.log').read_text(), 'GPU_DEPTH_AUDIT')
        evidence['shader_mode'] = result['shader_mode']
        evidence['read_color_buffers'] = result.get('read_color_buffers', False)
        assert not all(all(v & 0xffffff == 0x994433 for v in pair(r, 'ordinary')) for r in result['rows'])
        failed_configuration_controls.append(evidence)
    controls = []
    for batch, completed, passes in (('async', 8, 7), ('legacy', 1, 0), ('reference', 12, 12)):
        name = f'wp1327-depth-{batch}-0001'
        repeat = read(RUNTIME / name / 'repeat-result.json')
        assert repeat['planned_launches'] == 12 and repeat['completed_launches'] == completed
        assert len(repeat['runs']) == completed and repeat['selected_runtime_stopped']
        assert repeat['no_failure_observed'] is (passes == completed)
        runs = []
        for index in range(completed):
            evidence, result, config = closed_run(f'{name}/run-{index + 1:02}', index < passes)
            assert repeat['runs'][index]['result'] == result
            assert repeat['runs'][index]['runner_exit'] == (0 if index < passes else 1)
            if batch == 'reference':
                audit = one((RUNTIME / evidence['path'].removeprefix('reports/runtime/') / 'TTY.log').read_text(), 'READBACK_AUDIT')
                assert audit == dict(samples='32', changed='0', production_waits_added='0')
                evidence['reference_audit'] = audit
            runs.append(evidence)
        controls.append(dict(batch=batch, repeat_sha256=sha(RUNTIME / name / 'repeat-result.json'), runs=runs))
        assert len({r['eboot_sha256'] for r in runs}) == 1
        assert len({r['config_sha256'] for r in runs}) == 1
    for name in ('wp1327-depth-stable-0001', 'wp1327-depth-stable-coherent-0001'):
        evidence, result, config = closed_run(name, False)
        evidence['readback_audit'] = check_readback_audits((RUNTIME / name / 'TTY.log').read_text())
        evidence['write_depth_buffer'] = '  Write Depth Buffer: true' in config
        controls.append(evidence)
    assert controls[-2]['readback_audit']['mismatches']
    assert not controls[-2]['write_depth_buffer'] and controls[-1]['write_depth_buffer']
    assert controls[-2]['eboot_sha256'] == controls[-1]['eboot_sha256']
    assert v3[1]['readback_audit']['mismatches'] and v3[1]['gpu_depth_checked']
    # Retain hash identities of earlier control binaries without claiming their
    # superseded sources match the current tree.
    for root in (NATIVE.with_name('wp1326-first-person-probes-v3'), v3root, v4root, v5root, v6root,
                 NATIVE.with_name('wp1327-readback-audit-v1'), NATIVE.with_name('wp1327-readback-audit-v2')):
        identity = read(root / 'finalized-identity.json')
        verify(root / 'candidate-identity.json', identity['native_identity_sha256'])
        for probe in identity['probes']:
            for field in ('eboot', 'sfo'):
                verify(probe[field], probe[field + '_sha256'])
    report = dict(work_package='WP-1327', verification_passed=True,
                  audit_tool_sha256=sha(__file__),
                  runner_sha256=sha(ROOT / 'scripts/run-first-person-depth-probe-wp1326.ps1'),
                  repeat_runner_sha256=sha(ROOT / 'scripts/run-first-person-repeat-wp1327.ps1'),
                  host_checks_sha256=sha(ROOT / 'tests/renderer/test_depth_oracle_evidence_wp1327.py'),
                  current_native_source_verified=True, production_source_unchanged_from=BASE,
                  retained_files_rehashed=len(verified), verified_file_sha256=verified,
                  final_identity_sha256=sha(NATIVE / 'finalized-identity.json'),
                  latest_gpu_runs=latest, positive_gpu_checks=244, detected_negative_controls=5,
                  restored_binding_controls=20,
                  restored_binding_accepted=all(r['restored_binding_passed'] for r in latest),
                  earlier_gpu_controls=v3, intervening_oracle_controls=v4,
                  preserved_format_control=v5, failed_configuration_controls=failed_configuration_controls,
                  redundant_rebind_removal_control=v6,
                  readback_controls=controls,
                  raw_depth_readback_reliable=False, production_waits_added=0,
                  post_oracle_color_restoration_accepted=all(r['ordinary_colors_passed'] for r in latest),
                  native_gpu_target_behavior_checked=True, production_target_promotion_accepted=False,
                  native_gpu_target_behavior_accepted=all(r['aggregate_gpu_passed'] for r in latest),
                  openmw_callback_enabled=False, physical_ps3_evidence=False, frame_rate_evidence=False,
                  limits=['Two color sample points per eye on synthetic geometry; no full-game hand/weapon proof.',
                          'V7 visible ordinary draw after a rejected draw fails in every profile before any oracle rebind; restoration remains open.',
                          'Depth image-copy readback remains unreliable in the selected RPCS3 build.',
                          'Mono ordinary color reads after the intervening oracle fail; format, shader, color-read and rebind controls did not fix them.',
                          'Combined/raw probe failures are retained separately from the GPU depth checks.',
                          'No causal fence or shader-mode fix established; production synchronization unchanged.',
                          'Native target allocation/rollback and synchronization still need physical PS3 evidence.',
                          'Earlier binary identities are retained; only V7 source closure matches the current tree.',
                          'Temporary archive payload comparison is producer-time evidence only.'])
    args.output.write_bytes((json.dumps(report, indent=2) + '\n').encode())
    print(f'WP1327_ORACLE_AUDIT_PASS files={len(verified)} depth_checks=244 negative_controls=5 restoration_accepted=0 raw_readback_reliable=0 promotion=0')


if __name__ == '__main__':
    main()
