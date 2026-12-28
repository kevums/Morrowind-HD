"""Seal bounded map-restoration evidence without claiming a native runtime pass."""
import ast
import hashlib
import json
from pathlib import Path

from seal_map_save_memory_wp1395 import local_path

ROOT = Path(__file__).resolve().parents[1]


def main():
    output = ROOT/'reports/input/wp1396-completion-seal-v1.json'
    assert not output.exists()
    checked = {}

    def watch(value, expected=None):
        path = local_path(value)
        data = path.read_bytes()
        sha = hashlib.sha256(data).hexdigest()
        assert expected is None or sha == expected, str(path)
        assert str(path) not in checked or checked[str(path)] == sha
        checked[str(path)] = sha
        return data

    def read(value, expected=None):
        return json.loads(watch(value, expected))

    audit_path = ROOT/'reports/renderer/wp1396-map-restore-native-audit-v1.json'
    audit = read(audit_path)
    assert all(audit[k] for k in ('verification_passed','controls_reproduced_exactly',
        'source_restored','dependency_closure_verified','libpng14_host_tests_passed',
        'png_error_copy_bound_fixed','png_control_reproduced_exactly'))
    assert not any(audit[k] for k in ('runtime_tested','physical_ps3_evidence',
        'hardware_freeze_resolved','hardware_package_promoted','production_baseline_promoted'))
    native = read(audit['native_identity'], audit['native_identity_sha256'])
    compiled = read(native['compiler_result'], native['compiler_result_sha256'])
    assert native['units'] == compiled['units'] and native['link_passed']
    assert (native['rebuilt_game_objects'],native['retained_game_objects']) == (2,43)
    assert all(compiled[k] for k in ('all_consumers_compiled','source_restored','inputs_unchanged'))
    for p,h in compiled['protected_original_sha256'].items(): watch(p,h)
    for pair in compiled['objects'].values():
        assert pair['control']['sha256'] != pair['candidate']['sha256']
        for row in pair.values():
            watch(row['object'],row['sha256'])
            watch(row['object']+'.d',row['dependency_file_sha256'])
    source = read(native['source_manifest'],native['source_manifest_sha256'])
    assert source['reserve_bytes'] == 8388608
    for row in source['files']:
        for role in ('control','candidate'): watch(row[role],row[role+'_sha256'])
    for key in ('helper','root_helper'): watch(source[key],source['helper_sha256'])
    watch(source['patch'],source['patch_sha256'])
    host = read(native['host_result'],native['host_result_sha256'])
    assert all(host[k] for k in ('host_tests_passed','asan_ubsan','actual_globalmap_read_body',
        'actual_mapwindow_read_record_body','control_map_loss_reproduced',
        'candidate_matching_map_restored','desktop_preprocessed_tokens_unchanged',
        'changed_bounds_low_memory_load_rejected','changed_bounds_high_memory_resampling_reached'))
    version = read(native['png14_host_result'],native['png14_host_result_sha256'])
    assert version['host_result_sha256'] == native['host_result_sha256']
    assert all(version[k] for k in ('version_compatibility_passed','source_headers_match_ps3',
        'asan_ubsan','real_osg_png_plugin_recompiled','png_error_copy_bound_fixed'))
    assert version['libpng_version'] == '1.4.4'
    for report in (host,version):
        for p,h in report['checked_files_sha256'].items(): watch(p,h)
    codec = read(native['png_codec_result'],native['png_codec_result_sha256'])
    assert version['native_codec_result_sha256'] == native['png_codec_result_sha256']
    assert codec['retained_members'] == 14 and not codec['source_modified_in_place']
    for key in ('source','control_source','candidate_source','patch','original_archive','candidate_archive'):
        watch(codec[key],codec[key+'_sha256'])
    assert native['png_archive_sha256'] == codec['candidate_archive_sha256']
    assert codec['candidate_archive'] in native['link_command']
    assert codec['original_link_path'] not in native['link_command']
    directory = local_path(audit['native_identity']).parent
    watch(directory/'EBOOT.BIN',audit['eboot_sha256'])
    watch(directory/'openmw-wp1396-v1-linked.elf',audit['linked_sha256'])
    isolated = ROOT/'artifacts/diagnostics/wp1396-map-restore-isolated-nativepack-v1'
    boot = read(isolated/'boot-isolation.json')
    isolation = read(ROOT/'reports/renderer/wp1396-map-restore-isolation-v1.json')
    assert isolation['passed'] and isolation['isolation_exact']
    assert (isolation['replacement_strings'],isolation['executable_sections_unchanged']) == (152,5)
    assert isolation['native_identity_sha256'] == boot['native_identity_sha256'] == audit['native_identity_sha256']
    for line in watch(isolated/'SHA256SUMS').decode().splitlines():
        sha,p = line.split('  ',1)
        watch(p,sha)

    # Reconstruct the final generated tools; prior unused revisions remain evidence.
    derived = read(ROOT/'reports/input/wp1396-link-tool-derivation-v4.json')
    text = watch(derived['source'],derived['source_sha256']).decode().replace('\r\n','\n')
    for change in derived['changes']:
        assert text.count(change['old']) == change['count']
        text = text.replace(change['old'],change['new'])
    assert watch(derived['output'],derived['output_sha256']) == text.encode()
    shell = watch(derived['script_source'],derived['script_source_sha256']).decode().replace('\r\n','\n')
    shell = shell.replace('1395','1396').replace('map_save_memory','map_restore').replace('map-save-memory','map-restore')
    shell = shell.replace('native-objects-v1','native-objects-v2')
    assert watch(derived['script'],derived['script_sha256']) == shell.encode()
    for row in read(ROOT/'reports/input/wp1396-isolation-tool-derivation-v1.json')['derivations']:
        text = watch(ROOT/row['source'],row['source_sha256']).decode().replace('\r\n','\n')
        for change in row['changes']:
            assert text.count(change['old']) == change['count']
            text = text.replace(change['old'],change['new'])
        assert watch(ROOT/row['output'],row['output_sha256']) == text.encode()
    for number in range(1,4):
        row = read(ROOT/f'reports/input/wp1396-link-tool-derivation-v{number}.json')
        retained = ROOT/f'artifacts/diagnostics/wp1396-link-tools-v{number}'
        watch(retained/'build_map_restore_wp1396.py',row['output_sha256'])
        if (retained/'link-map-restore-wp1396.sh').exists():
            watch(retained/'link-map-restore-wp1396.sh',row['script_sha256'])

    failures = {}
    for label,name in (
        ('old_codec_error_string_overread','wp1396-map-restore-png14-host-v3/candidate/stderr.txt'),
        ('old_strip16_conversion_probe','wp1396-png14-conversion-probe-v1/stdout.txt')):
        path = ROOT/'artifacts/diagnostics'/name
        failures[label] = dict(path=str(path),sha256=hashlib.sha256(watch(path)).hexdigest())
    assert b'global-buffer-overflow' in watch(failures['old_codec_error_string_overread']['path'])
    # Preserve used tool/source copies for superseded runs instead of asserting
    # that their watched working-tree files still match the final implementation.
    for directory in (ROOT/'artifacts/diagnostics').glob('wp1396*'):
        for name in ('checker-used.py','test-used.cpp','compiler-used.py','builder-used.py'):
            if (directory/name).is_file(): watch(directory/name)
    for number in (1,2):
        prior = read(ROOT/f'artifacts/diagnostics/wp1396-map-restore-source-v{number}/source-manifest.json')
        watch(prior['helper'],prior['helper_sha256'])

    package = ROOT/'artifacts/updates/wp1385-v2.47-controller-release/openmw-ps3-wp1385-v2.47-controller-release-update.gnpdrm.pkg'
    watch(package,'314c40f997e459d0ceda49128dfe0a51288d395862a63c92440b39d2f7086e02')
    for path in (ROOT/'tools').glob('*wp1396.py'):
        ast.parse(watch(path).decode(),filename=str(path))
    watch(ROOT/'tests/renderer/map_restore_wp1396.cpp')
    for name in ('wp1396-map-restore.md','current-handoff.md'): watch(ROOT/'docs'/name)
    result = dict(work_package='WP-1396',candidate_sealed=True,native_game_compiled=True,
        native_link_passed=True,control_engine_objects_reproduced=2,changed_engine_objects=2,
        retained_other_engine_objects=43,png_control_object_reproduced=True,
        png_changed_members=1,png_retained_members=14,png_error_copy_bound_fixed=True,
        host_same_size_low_memory_map_restored=True,host_codec_versions=['1.6.43','1.4.4'],
        host_asan_ubsan=True,host_workspace_bytes=262448,ps3_codec_host_arena_peak_bytes=61488,
        changed_bounds_low_memory_load_rejected=True,runtime_isolation_verified=True,
        native_audit=str(audit_path),native_audit_sha256=hashlib.sha256(watch(audit_path)).hexdigest(),
        native_identity_sha256=audit['native_identity_sha256'],
        isolated_eboot_sha256=hashlib.sha256(watch(isolated/'EBOOT.BIN')).hexdigest(),
        preserved_superseded_evidence=failures,latest_hardware_package_unchanged=True,
        runtime_tested=False,physical_ps3_tested=False,hardware_freeze_resolved=False,
        full_goal_status='active',checked_files_sha256=checked)
    output.write_bytes((json.dumps(result,indent=2)+'\n').encode())
    print('WP1396_CANDIDATE_SEAL_PASS files='+str(len(checked))+' runtime_pending=1')


if __name__ == '__main__':
    main()
