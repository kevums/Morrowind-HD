"""Seal the map-loss evidence and audited native candidate; runtime stays pending."""
import ast
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def local_path(value):
    value = str(value)
    if str(ROOT).startswith('/mnt/'):
        if ':' in value:
            return ROOT/value.replace('\\', '/').split('/openmw-ps3/', 1)[1]
        return Path(value)
    if value.startswith('/mnt/f/'):
        return Path('F:/'+value[7:])
    if value.startswith('/'):
        return Path('//wsl.localhost/Ubuntu-24.04'+value)
    return Path(value)


def main():
    checked = {}

    def watch(path, expected=None):
        p = local_path(path)
        raw = p.read_bytes()
        h = hashlib.sha256(raw).hexdigest()
        assert expected is None or h == expected, str(p)
        assert str(p) not in checked or checked[str(p)] == h, str(p)
        checked[str(p)] = h
        return raw

    def read(path, expected=None):
        return json.loads(watch(path, expected))

    output = ROOT/'reports/input/wp1395-completion-seal-v1.json'
    assert not output.exists()
    audit = read(ROOT/'reports/renderer/wp1395-map-save-memory-native-audit-v1.json')
    assert audit['verification_passed'] and audit['controls_reproduced_exactly']
    assert audit['source_restored'] and audit['dependency_closure_verified']
    assert not audit['runtime_tested'] and not audit['physical_ps3_evidence']
    native = read(audit['native_identity'], audit['native_identity_sha256'])
    compiled = read(native['compiler_result'], native['compiler_result_sha256'])
    assert native['units'] == compiled['units'] and native['link_passed']
    assert compiled['all_consumers_compiled'] and compiled['source_restored'] and compiled['inputs_unchanged']
    assert (native['rebuilt_game_objects'], native['retained_game_objects']) == (1, 44)
    assert not native['low_memory_map_restore_fixed'] and not native['hardware_freeze_resolved']
    source = read(native['source_manifest'], native['source_manifest_sha256'])
    for row in source['files']:
        for role in ('original', 'control', 'candidate'):
            watch(row[role], row[role+'_sha256'])
    for p, h in compiled['protected_original_sha256'].items():
        watch(p, h)
    for pair in compiled['objects'].values():
        assert pair['control']['sha256'] != pair['candidate']['sha256']
        for row in pair.values():
            watch(row['object'], row['sha256'])
            watch(row['object']+'.d', row['dependency_file_sha256'])
    host = read(native['host_result'], native['host_result_sha256'])
    assert host['host_tests_passed'] and host['asan_ubsan'] and host['real_osg_image_and_png']
    assert host['control_full_image_clone_bytes_per_preparation'] == 3297024
    assert host['candidate_full_image_clones_per_preparation'] == 0
    loss = read(ROOT/'reports/input/wp1395-map-loss-review-v1.json')
    assert loss['explored_map_pixels_lost_on_low_memory_reload']
    assert [row['alpha_nonzero_pixels'] for row in loss['saves']] == [192, 192, 0]
    for p, h in loss['checked_files_sha256'].items():
        watch(p, h)
    prior = read(ROOT/'reports/input/wp1394-interior-preview-review-v1.json',
        '095eed2de995815065ddaa5e9341808dff91ff9aa7df61618f9cf7bd8b78ce4e')
    tty = ROOT/'reports/runtime/wp1394-interior-preview-0001/TTY.log'
    tty_hash = next(h for p, h in prior['checked_files_sha256'].items()
                   if p.replace('\\', '/').endswith('/wp1394-interior-preview-0001/TTY.log'))
    text = watch(tty, tty_hash).decode()
    skips = [line for line in text.splitlines() if 'GLOBAL_MAP_RESTORE_POLICY' in line and 'skip_image=1' in line]
    assert len(skips) == 2 and all('available=8101888 reserve=8388608' in line for line in skips)
    assert 'compressed_bytes=4616' in skips[0] and 'compressed_bytes=3275' in skips[1]
    directory = local_path(audit['native_identity']).parent
    watch(directory/'EBOOT.BIN', audit['eboot_sha256'])
    watch(directory/'openmw-wp1395-v1-linked.elf', audit['linked_sha256'])
    isolated = ROOT/'artifacts/diagnostics/wp1395-map-save-memory-isolated-nativepack-v1'
    boot = read(isolated/'boot-isolation.json')
    isolation = read(ROOT/'reports/renderer/wp1395-map-save-memory-isolation-v1.json')
    assert isolation['passed'] and isolation['isolation_exact'] and isolation['executable_sections_unchanged'] == 5
    assert isolation['native_identity_sha256'] == audit['native_identity_sha256'] == boot['native_identity_sha256']
    for line in watch(isolated/'SHA256SUMS').decode().splitlines():
        h, p = line.split('  ', 1)
        watch(p, h)
    for name in ('wp1395-native-tool-derivation-v1.json', 'wp1395-isolation-tool-derivation-v1.json'):
        for row in read(ROOT/'reports/input'/name)['derivations']:
            text = watch(ROOT/row['source'], row['source_sha256']).decode().replace('\r\n', '\n')
            for c in row['changes']:
                assert text.count(c['old']) == c['count']
                text = text.replace(c['old'], c['new'])
            assert watch(ROOT/row['output'], row['output_sha256']) == text.encode()
    package = ROOT/'artifacts/updates/wp1385-v2.47-controller-release/openmw-ps3-wp1385-v2.47-controller-release-update.gnpdrm.pkg'
    watch(package, '314c40f997e459d0ceda49128dfe0a51288d395862a63c92440b39d2f7086e02')
    for path in (ROOT/'tools').glob('*wp1395.py'):
        ast.parse(watch(path).decode(), filename=str(path))
    for path in (ROOT/'overlays/openmw-0.51.0').glob('wp1395-*.patch'):
        watch(path)
    watch(ROOT/'tests/renderer/map_save_memory_wp1395.cpp')
    for name in ('wp1395-map-save-memory.md', 'current-handoff.md'):
        watch(ROOT/'docs'/name)
    result = dict(work_package='WP-1395', candidate_sealed=True, native_game_compiled=True,
        native_link_passed=True, control_objects_reproduced=1, candidate_objects_compiled=1,
        changed_objects=1, retained_other_objects=44, source_restored=True,
        prior_map_loss_confirmed=True, prior_map_restore_skips=skips,
        host_full_image_clone_bytes_removed_per_prepare=3297024,
        runtime_isolation_verified=True, latest_hardware_package_unchanged=True,
        runtime_tested=False, low_memory_map_restore_fixed=False, hardware_freeze_resolved=False,
        full_goal_status='active', checked_files_sha256=checked)
    output.write_bytes((json.dumps(result, indent=2)+'\n').encode())
    print('WP1395_CANDIDATE_SEAL_PASS files='+str(len(checked))+' runtime_pending=1')


if __name__ == '__main__':
    main()
