#!/usr/bin/env python3
"""Separate GPU color contents from stale raw copies in CLOSED native probes."""
import argparse
import json
from pathlib import Path
import re
import subprocess

from analyze_first_person_probes_wp1326 import ROOT, RUNTIME, read, sha, pair

NATIVE = ROOT / 'artifacts/diagnostics/wp1328-color-visibility-v2'
BASE = '7a02c01f'


def fields(tty, marker):
    return [dict(re.findall(r'(\w+)=([^ \r\n]+)', line)) for line in tty.splitlines()
            if line.startswith('OPENMW_PS3_WP1328_' + marker + ' ')]


def contract(case):
    hand = case >= 12
    negative = case == 36
    local = case - 12 if hand else case
    steps = 2 if negative else local % 3 + 1
    scenario = (local % 12) // 3 if hand and not negative else 0
    interleaved = not negative and local >= (12 if hand else 6)
    writes = not hand and (local // 3) % 2 == 1
    # Derive fixed RGB blends in integer channels; allow at most one LSB for
    # render-target quantization when an alpha blend contributes to the result.
    brown, green, blue = 0x994433, 0x33cc55, 0x334499
    def blend(a, b):
        return sum(((((a >> s) & 255) + ((b >> s) & 255)) // 2) << s for s in (0, 8, 16))
    transparent = blend(brown, blue)
    hand_left = transparent if scenario == 1 else blend(transparent, green) if scenario == 2 else green
    nominal = (hand_left, transparent)
    expected = ((brown, brown) if steps == 3 or negative else nominal) if hand else (
        (green, green) if steps == 3 else (brown, brown))
    tolerance = int(hand and steps != 3 and not negative)
    return dict(steps=steps, scenario=scenario, interleaved=int(interleaved), depth_write=int(writes),
                first_person_passes=(1 if scenario == 3 else 2) if hand else 0,
                negative=int(negative), tolerance=tolerance, expected=expected, nominal=nominal)


def matches(pixels, expected, tolerance):
    return all(abs(((a >> shift) & 255) - ((b >> shift) & 255)) <= tolerance
               for a, b in zip(pixels, expected, strict=True) for shift in (0, 8, 16))


def check_rows(rows, views, revision):
    cases = 12 if revision == 1 else 37
    assert [(int(r['case']), int(r['eye'])) for r in rows] == [(c, e) for c in range(cases) for e in range(views)]
    checked = []
    for row in rows:
        c = contract(int(row['case']))
        for key in ('steps', 'depth_write', 'interleaved', 'first_person_passes'):
            assert int(row[key]) == c[key], (row, key)
        if revision >= 2:
            for key in ('scenario', 'negative', 'tolerance'):
                assert int(row[key]) == c[key], (row, key)
            expected = pair(row, 'expected')
        else:
            assert re.fullmatch('[0-9a-f]{8}', row['expected'])
            expected = (int(row['expected'], 16),) * 2
        assert tuple(v & 0xffffff for v in expected) == c['expected']
        passed = {}
        for pixels, flag in (('raw', 'raw_passed'), ('gpu', 'gpu_passed'), ('after', 'after_passed')):
            passed[pixels] = matches(pair(row, pixels), c['expected'], c['tolerance'])
            assert int(row[flag]) == int(passed[pixels]), (row, flag)
        # Failure remains representable. The caller decides whether these
        # observations establish a GPU pass; raw and GPU cannot substitute.
        detected = c['negative'] and passed['gpu'] and not matches(pair(row, 'gpu'), c['nominal'], 1)
        if revision >= 2:
            assert int(row['detected']) == int(detected)
        checked.append(dict(case=int(row['case']), eye=int(row['eye']), **passed, detected=bool(detected),
                            expected_rgb=list(c['expected']), tolerance=c['tolerance']))
    return checked


def verify_native(verify):
    native = read(NATIVE / 'candidate-identity.json')
    final = read(NATIVE / 'finalized-identity.json')
    assert native['passed'] and native['inputs_unchanged'] and not native['changed_inputs']
    assert native['probe_kind'] == 'color-visibility'
    assert final['passed'] and final['protected_originals_verified'] == 39
    verify(NATIVE / 'candidate-identity.json', final['native_identity_sha256'])
    verify(native['baseline'], native['baseline_sha256'])
    verify(native['source_manifest'], native['source_manifest_sha256'])
    manifest = read(native['source_manifest'])
    assert manifest['revision'] == 2 and manifest['work_package'] == 'WP-1328'
    for group in ('source_sha256', 'auxiliary_sha256'):
        for path, expected in manifest[group].items():
            verify(ROOT / path, expected)
    for path, expected in native['expected_source_and_dependency_sha256'].items():
        verify(Path(path), expected)
    for unit in native['units']:
        verify(unit['candidate_object'], unit['candidate_sha256'])
        verify(unit['candidate_object'] + '.d', unit['generated_dependencies_sha256'])
        verify(unit['original_object'], unit['original_sha256'])
    assert native['ordered_archive_payloads_verified']  # Producer-time check; archive deleted.
    restoration = read(NATIVE / 'FULL-RESTORATION-RECHECK.json')
    assert len(restoration['files']) == 39 and all(f['passed'] for f in restoration['files'])
    for file in restoration['files']:
        verify(file['path'], file['expected_sha256'])
    assert {p['profile'] for p in final['probes']} == {0, 2, 4}
    for built, completed in zip(native['probes'], final['probes'], strict=True):
        assert built['profile'] == completed['profile']
        assert '-DOPENMW_PS3_COLOR_VISIBILITY_PROBE=1' in built['compile_command']
        verify(built['object'], built['object_sha256'])
        verify(built['raw'], built['raw_sha256'])
        assert built['raw_sha256'] == completed['raw_sha256']
        for field in ('linked', 'eboot', 'sfo'):
            verify(completed[field], completed[field + '_sha256'])
        directory = Path(built['raw']).parent
        imports = read(directory / 'imports.json')
        assert imports['passed'] and imports['import_count_total'] == 288
        assert 'branches=0' in (directory / 'inline-savres.txt').read_text()
    for path in manifest['source_sha256']:
        if path.endswith('/first_person_probe_main.cpp'):
            continue  # Diagnostic entry gains an explicitly compiled mode.
        old = subprocess.check_output(['git', 'show', f'{BASE}:{path}'], cwd=ROOT).decode()
        current = (ROOT / path).read_text()
        if path.endswith('/RsxRenderDevice.cpp'):
            current, count = re.subn(r'    bool RsxRenderDevice::runColorVisibilityProbe\(\).*?(?=    bool RsxRenderDevice::runFirstPersonDepthProbe\()',
                                    '', current, flags=re.S)
            assert count == 1
        elif path.endswith('/RsxRenderDevice.hpp'):
            current, count = re.subn(r'        bool runColorVisibilityProbe\(\);\n', '', current)
            assert count == 1
        assert old == current, 'Production change: ' + path
    return final


def audit_run(name, identity, revision):
    directory = RUNTIME / name
    result = read(directory / 'result.json')
    tty = (directory / 'TTY.log').read_text()
    rpc = (directory / 'RPCS3.log').read_text(encoding='utf-8-sig')
    config = (directory / 'effective-config.yml').read_text()
    for flag in ('runtime_stopped', 'original_files_restored', 'probe_files_unchanged',
                 'static_decoder_observed', 'shader_mode_observed'):
        assert result[flag], (name, flag)
    assert not result['timed_out'] and not result['faults']
    assert result['probe_kind'] == 'ColorVisibility'
    assert result['config_sha256_before'] == result['config_sha256_after'] == sha(directory / 'pretest-backup/config.yml')
    assert result['tty_sha256'] == sha(directory / 'TTY.log') and result['rpc_sha256'] == sha(directory / 'RPCS3.log')
    assert 'PPU Decoder: Interpreter (static)' in rpc
    assert not re.search(r'CELL_ENOMEM|PPU Trap!|Emulation has been frozen|Access violation|Fatal error:', rpc)
    assert result['shader_mode'] == 'Async Recompiler with Shader Interpreter'
    for line in ('  Read Depth Buffer: true', '  Write Depth Buffer: false',
                 '  Read Color Buffers: false', '  Write Color Buffers: true',
                 '  Shader Mode: Async Recompiler with Shader Interpreter'):
        assert line in config
    profile = result['profile']
    views = 1 if profile == 0 else 2
    assert tty.count(f'OPENMW_PS3_WP1326_PROBE_BEGIN profile={profile}') == 1
    completed = next(p for p in identity['probes'] if p['profile'] == profile)
    for key in ('eboot_sha256', 'sfo_sha256'):
        assert result[key] == completed[key]
    rows = fields(tty, 'COLOR_RESULT')
    assert rows == result['rows']
    checked = check_rows(rows, views, revision)
    for row in rows:
        assert row['size'] == ('960x1080' if profile == 4 else '1280x720')
        assert row['witness_size'] == '64x64'
    audits = fields(tty, 'COLOR_AUDIT')
    assert len(audits) == 1
    audit = audits[0]
    raw_failures = sum(not r['raw'] or not r['after'] for r in checked)
    gpu_failures = sum(not r['gpu'] for r in checked)
    recovered = sum(not r['raw'] and r['after'] for r in checked)
    negatives = sum(r['detected'] for r in checked)
    for key, expected in (('checks', len(rows)), ('raw_failures', raw_failures), ('gpu_failures', gpu_failures),
                          ('recovered_after_witness', recovered), ('production_waits_added', 0)):
        assert int(audit[key]) == expected, (name, key)
    if revision >= 2:
        assert int(audit['negative_controls']) == negatives == views
    else:
        assert audit['first_person_passes'] == '0' and negatives == 0
    combined = raw_failures == gpu_failures == 0 and (revision == 1 or negatives == views)
    assert all(result[k] is combined for k in ('passed', 'complete', 'pixels_passed', 'guest_exited_zero'))
    assert tty.count(f'OPENMW_PS3_WP1326_PROBE_END passed={int(combined)} stage=color_visibility') == 1
    assert f'_sys_process_exit(status={0 if combined else 2},' in rpc
    assert not fields(tty, 'COLOR_FAIL')
    # Intermediate copies are observations, not proof of the source GPU image.
    intermediate = fields(tty, 'INTERLEAVED')
    expected_order = [(case, eye, step) for case in range(12 if revision == 1 else 37)
                      if contract(case)['interleaved'] for eye in range(views) for step in range(contract(case)['steps'])]
    assert [(int(r['case']), int(r['eye']), int(r['step'])) for r in intermediate] == expected_order
    assert gpu_failures == 0, 'GPU source contents do not match the rendering contract'
    # The controlled stale-copy failure must remain in the evidence.
    assert [r['case'] for r in checked if not r['raw'] or not r['after']] == [
        case for case in ((8, 11) if revision == 1 else (8, 11, 26, 29, 32, 35)) for _ in range(views)]
    for observation in checked:
        c = contract(observation['case'])
        if not c['interleaved']:
            assert observation['raw'] and observation['gpu'] and observation['after']
    return dict(path=str(directory.relative_to(ROOT)), profile=profile, revision=revision,
                result_sha256=sha(directory / 'result.json'), tty_sha256=sha(directory / 'TTY.log'),
                rpc_sha256=sha(directory / 'RPCS3.log'), config_sha256=sha(directory / 'effective-config.yml'),
                eboot_sha256=result['eboot_sha256'], sfo_sha256=result['sfo_sha256'],
                rows=rows, checked=checked, intermediate=intermediate, audit=audit,
                raw_failures=raw_failures, gpu_failures=gpu_failures, negative_controls=negatives,
                combined_probe_passed=combined, closed_and_restored=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    verified = {}
    def verify(path, expected):
        assert sha(path) == expected, str(path)
        verified[str(path)] = expected
    final = verify_native(verify)
    latest = [audit_run(f'wp1328-color-{mode}-0002', final, 2) for mode in ('mono', 'framepacked', 'sbs')]
    prior = NATIVE.with_name('wp1328-color-visibility-v1')
    earlier_identity = read(prior / 'finalized-identity.json')
    verify(prior / 'candidate-identity.json', earlier_identity['native_identity_sha256'])
    for probe in earlier_identity['probes']:
        for field in ('eboot', 'sfo'):
            verify(probe[field], probe[field + '_sha256'])
    controls = [audit_run(f'wp1328-color-{mode}-0001', earlier_identity, 1) for mode in ('mono', 'framepacked', 'sbs')]
    previous_report = ROOT / 'reports/renderer/wp1327-depth-oracle-verification.json'
    previous = read(previous_report)
    assert previous['positive_gpu_checks'] == 244 and previous['detected_negative_controls'] == 5
    assert previous['production_target_promotion_accepted'] is False
    # The production-source comparison above establishes that the target code
    # checked by those depth probes is unchanged. Do not relabel their failed
    # raw/color controls as passing or claim to have rerun them here.
    report = dict(work_package='WP-1328', verification_passed=True,
                  source_unchanged_outside_diagnostics_from=BASE,
                  current_native_source_verified=True, retained_files_rehashed=len(verified),
                  verified_file_sha256=verified, final_identity_sha256=sha(NATIVE / 'finalized-identity.json'),
                  audit_tool_sha256=sha(__file__), runner_sha256=sha(ROOT / 'scripts/run-first-person-depth-probe-wp1326.ps1'),
                  host_checks_sha256=sha(ROOT / 'tests/renderer/test_color_visibility_evidence_wp1328.py'),
                  latest_runs=latest, ordinary_draw_controls=controls,
                  positive_gpu_color_cases=180, detected_negative_controls=5,
                  first_person_gpu_color_cases=120, raw_copy_failures=30,
                  previous_depth_evidence_sha256=sha(previous_report),
                  synthetic_gpu_color_contract_accepted=True, raw_color_readback_reliable=False,
                  production_waits_added=0, openmw_callback_enabled=False,
                  hardware_package_changed=False, physical_ps3_evidence=False, frame_rate_evidence=False,
                  limits=['Standalone synthetic geometry and two points per view; actual game hand callback remains unimplemented.',
                          'Each color case/eye has its own frame; retained left opaque depth relies on the earlier independent depth tests.',
                          'All final combined probes still fail their raw-copy gate; GPU witness checks do not erase those failures.',
                          'Readback coherence failure is established for selected RPCS3/settings; physical PS3 behavior is untested.',
                          'GPU texture witness uses 32 KiB of diagnostic target storage; it is not a per-frame production workaround.',
                          'Earlier native archive payload comparison is producer-time evidence only.'])
    assert sum(len(r['rows']) for r in latest) == 185
    assert sum(r['negative_controls'] for r in latest) == 5
    assert sum(r['raw_failures'] for r in latest) == 30
    args.output.write_bytes((json.dumps(report, indent=2) + '\n').encode())
    print(f'WP1328_COLOR_AUDIT_PASS files={len(verified)} gpu_positive_cases=180 negative_controls=5 raw_failures=30 callback_enabled=0')


if __name__ == '__main__':
    main()
