"""Seal tested thumbnail changes, preserving failures and hardware limitations."""
import hashlib
import json
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[1]


def local(path):
    text = str(path)
    match = re.match(r'^/mnt/([a-z])/(.*)$', text)
    if match: return Path(match[1].upper()+':/'+match[2])
    if text.startswith('/'):
        return Path('//wsl.localhost/Ubuntu-24.04'+text)
    return Path(path)


def main():
    assert 'rpcs3.exe' not in subprocess.check_output(['tasklist', '/FI', 'IMAGENAME eq rpcs3.exe', '/NH'], text=True).lower()
    output = ROOT/'reports/input/wp1422-completion-v1.json'; assert not output.exists()
    checked = {}
    def watch(path, expected=None):
        path = local(path).resolve(strict=True)
        if str(path) not in checked:
            with path.open('rb') as stream: checked[str(path)] = hashlib.file_digest(stream, 'sha256').hexdigest()
        assert expected is None or checked[str(path)] == expected, str(path)
        return path
    def load(path): return json.loads(watch(path).read_bytes())
    def verify(record):
        for path, digest in record['checked_files_sha256'].items(): watch(path, digest)
    for version in (2, 3):
        host = load(ROOT/f'artifacts/diagnostics/wp1422-save-preview-budget-host-v{version}/result.json')
        assert host['host_tests_passed'] and host['asan_ubsan'] and not host['reserve_lowered']
        verify(host)
        edges = load(ROOT/f'artifacts/diagnostics/wp1422-save-preview-budget-edges-v{version}/result.json')
        assert edges['passed'] and edges['candidate_publishes_at_observed_memory']
        verify(edges)
    for version in (1, 2):
        native = load(ROOT/f'reports/renderer/wp1422-save-preview-budget-link-audit-v{version}.json')
        assert native['verification_passed'] and native['control_reproduced_exactly'] and native['source_restored']
        assert (native['rebuilt_game_objects'], native['retained_game_objects']) == (1, 51)
        verify(native)
        boot = load(ROOT/f'artifacts/diagnostics/wp1422-save-preview-budget-isolated-nativepack-v{version}/boot-isolation.json')
        watch(ROOT/f'reports/renderer/wp1422-save-preview-budget-link-audit-v{version}.json', boot['native_audit_sha256'])
        assert boot['native_identity_sha256'] == native['native_identity_sha256']
        watch(ROOT/f'artifacts/diagnostics/wp1422-save-preview-budget-isolated-nativepack-v{version}/EBOOT.BIN', boot['eboot_sha256'])
        review = load(ROOT/f'reports/renderer/wp1422-save-preview-review-v{version}.json')
        assert review['scoped_passed'] == (version == 2)
        assert review['failed_checks'] == (['bounded_decoder_used'] if version == 1 else [])
        verify(review)
        evidence = ROOT/f'reports/runtime/wp1422-save-preview-{version:04d}'
        closure = load(evidence/'host-closure.json')
        assert closure['owned_processes_stopped'] and closure['exclusive_lease_probe_passed'] and closure['lock_retained']
        for path in evidence.rglob('*'):
            if path.is_file(): watch(path)
    visual = load(ROOT/'reports/renderer/wp1422-save-preview-acceptance-v1.json'); verify(visual)
    assert visual['both_native_frames_inspected'] and visual['thumbnail_visible_in_both']
    assert not visual['observed_wp1419_low_memory_value_reproduced_natively']
    source = load(ROOT/'artifacts/diagnostics/wp1422-save-preview-budget-source-v3/source-manifest.json')
    watch(ROOT/'overlays/openmw-0.51.0/wp1422-ps3-save-preview-budget.patch', source['patch_sha256'])
    helper, = [row for row in source['files'] if row['relative'].endswith('SavePreviewJpegMemory.hpp')]
    watch(ROOT/helper['relative'], helper['candidate_sha256'])
    for directory in (ROOT/'artifacts/diagnostics').glob('wp1422-save-preview-budget-*'):
        for path in directory.rglob('*'):
            if path.is_file(): watch(path)
    for directory in ('tools', 'scripts', 'docs', 'tests/renderer', 'overlays/openmw-0.51.0', 'reports/input', 'reports/renderer'):
        for path in (ROOT/directory).glob('*1422*'):
            if path.is_file(): watch(path)
    watch(ROOT/'.gitattributes')
    result = dict(work_package='WP-1422', source_version=3, native_version=2,
        host_sanitizers_and_boundaries_passed=True, native_control_elf_reproduced_exactly=True,
        rebuilt_game_objects=1, retained_game_objects=51, reserve_bytes=8388608,
        decode_admission_bytes=327680, jpeg_arena_bytes=163840,
        closed_scoped_runtime_checks_passed=56, thumbnail_visually_verified=True,
        ordinary_load_and_return_observed=True, original_failed_attempts_retained=True,
        native_low_memory_regression_comparison=False, all_owned_sessions_closed=True,
        latest_hardware_package='WP1421 v2.54', hardware_package_changed=False,
        physical_ps3_tested=False, hardware_freeze_resolved=False, stereo_retested=False,
        fps_established=False, production_baseline_promoted=False, full_goal_complete=False,
        files_rehashed=len(checked), checked_files_sha256=checked)
    output.write_bytes((json.dumps(result, indent=2)+'\n').encode())
    print('WP1422_SEALED files='+str(len(checked))+' checks=56 thumbnail_visible=1 physical=0')


if __name__ == '__main__': main()
