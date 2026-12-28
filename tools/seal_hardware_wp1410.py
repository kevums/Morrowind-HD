"""Bind the audited hardware package to its closed runtime and packaging evidence."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    output = ROOT/'reports/input/wp1410-completion-v1.json'
    assert not output.exists()
    checked = {}

    def read(path, expected=None):
        path = Path(path).resolve(strict=True)
        raw = path.read_bytes()
        value = hashlib.sha256(raw).hexdigest()
        assert expected is None or value == expected, str(path)
        checked[str(path)] = value
        return raw

    def load(path): return json.loads(read(path))

    closure = load(ROOT/'reports/input/wp1410-package-closure-v1.json')
    assert closure['all_owned_sessions_closed'] and closure['exclusive_lease_probe_passed']
    assert closure['lock_retained'] and not closure['rpcs3_running']
    assert not closure['controller_helpers_running']
    assert closure['package_session_exit_code'] == closure['package_audit_session_exit_code'] == 0
    audit = load(ROOT/'reports/input/wp1410-hardware-package.json')
    assert audit['raw_package_verified'] and audit['raw_payloads_verified'] == 398
    assert audit['immutable_base_unchanged'] and audit['finalized_header_verified']
    assert audit['version'] == '02.51' and audit['title_id'] == 'OMWP00010'
    assert audit['mono_frame_packed_rendering_passed'] and not audit['hardware_freeze_resolved']
    external = {}
    for path, expected in audit['checked_files_sha256'].items():
        if path.startswith('/mnt/f/DEV/OpenMW PS3/openmw-ps3/'):
            read(ROOT/path.split('/openmw-ps3/', 1)[1], expected)
        else:
            assert path == '/home/kevums/.local/ps3dev-host-tools-e965e3d8/pkg.py', path
            external[path] = expected
    runtime = load(ROOT/'reports/input/wp1409-completion-v1.json')
    assert runtime['weapon_paths_verified'] and runtime['static_observations_verified']
    assert runtime['all_sessions_closed'] and runtime['candidate_eboot_sha256'] == audit['eboot_sha256']
    for path, expected in runtime['checked_files_sha256'].items(): read(path, expected)
    derivation = load(ROOT/'reports/input/wp1410-package-derivation-v1.json')
    assert derivation['runtime_seal_sha256'] == checked[str(ROOT/'reports/input/wp1409-completion-v1.json')]
    for row in derivation['derivations']:
        text = read(ROOT/row['source'], row['source_sha256']).decode().replace('\r\n', '\n')
        for change in row['changes']:
            assert text.count(change['old']) == change['count']
            text = text.replace(change['old'], change['new'])
        assert read(ROOT/row['output'], row['output_sha256']) == text.encode()
    package = ROOT/audit['final_package'].split('/openmw-ps3/', 1)[1]
    read(package, audit['final_package_sha256'])
    assert package.stat().st_size == audit['final_package_bytes']
    for name in ('tools/derive_uniform_package_wp1410.py', 'docs/wp1410-renderer-hardware-update.md'):
        read(ROOT/name)
    read(__file__)
    result = dict(work_package='WP-1410', package_created=True,
        package=str(package), package_bytes=audit['final_package_bytes'],
        package_sha256=audit['final_package_sha256'], eboot_sha256=audit['eboot_sha256'],
        package_version='02.51', title_id='OMWP00010', settings_profile='OPENMWPS3-W1408',
        all_owned_sessions_closed=True, native_rebuilt_this_turn=False,
        runtime_observations_verified=6, scoped_checks_passed=318,
        physical_ps3_tested=False, hardware_freeze_resolved=False,
        performance_target_verified=False, sequential_candidate_retested=False,
        production_baseline_promoted=False, full_goal_complete=False,
        files_rehashed=len(checked), external_files_verified_by_completed_linux_audit=external,
        checked_files_sha256=checked)
    output.write_bytes((json.dumps(result, indent=2)+'\n').encode())
    print(f'WP1410_SEALED package={package.name} files={len(checked)} hardware_acceptance=0')


if __name__ == '__main__': main()
