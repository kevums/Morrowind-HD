"""Seal the native menu candidate and distinguish host checks from runtime evidence."""
import ast
import json
from pathlib import Path

from check_map_save_memory_wp1395 import local_path
from prepare_menu_focus_wp1400 import ROOT, BASE_SHA, TARGETS, digest, transform


def main():
    output = ROOT/'reports/input/wp1400-completion-seal-v1.json'
    assert not output.exists()
    checked = {}

    def watch(value, expected=None):
        path = local_path(str(value)).resolve(strict=True)
        value = digest(path)
        assert expected is None or value == expected, str(path)
        assert str(path) not in checked or checked[str(path)] == value, str(path)
        checked[str(path)] = value
        return path

    def read(path, expected=None):
        return json.loads(watch(path, expected).read_bytes())

    audit_path = ROOT/'reports/renderer/wp1400-menu-focus-native-audit-v1.json'
    audit = read(audit_path)
    assert all(audit[key] for key in ('verification_passed', 'controls_reproduced_exactly',
        'source_restored', 'dependency_closure_verified', 'actual_controller_handler_host_tested',
        'restored_focus_navigation_correct', 'png_error_copy_bound_fixed'))
    assert not any(audit[key] for key in ('runtime_tested', 'physical_ps3_evidence',
        'hardware_freeze_resolved', 'hardware_package_promoted', 'production_baseline_promoted'))
    # The independent audit has already rehashed the complete retained closure.
    native = read(audit['native_identity'], audit['native_identity_sha256'])
    assert native['baseline_sha256'] == BASE_SHA and native['link_passed']
    assert (native['rebuilt_game_objects'], native['retained_game_objects']) == (1, 44)
    compiled = read(native['compiler_result'], native['compiler_result_sha256'])
    control = read(compiled['control_result'], compiled['control_result_sha256'])
    assert control['all_controls_reproduced'] and control['source_restored']
    assert native['units'] == compiled['units'] and set(compiled['objects']) == set(TARGETS)
    assert all(not row['candidate'][key] for row in compiled['objects'].values()
               for key in ('added_dependencies', 'removed_dependencies'))
    source = read(native['source_manifest'], native['source_manifest_sha256'])
    assert source['class_layout_unchanged'] and not source['keyboard_mouse_path_changed']
    assert len(source['files']) == 1
    for row in source['files']:
        before = watch(row['control'], row['control_sha256']).read_text()
        after = watch(row['candidate'], row['candidate_sha256']).read_text()
        assert transform(row['relative'], before) == after
    for row in source['patches']:
        watch(row['path'], row['sha256'])
    host = read(native['host_result'], native['host_result_sha256'])
    assert all(host[key] for key in ('host_tests_passed', 'asan_ubsan', 'actual_controller_handler_tested',
        'control_restored_focus_mismatch_reproduced', 'candidate_restored_focus_navigation_correct',
        'class_layout_unchanged', 'desktop_preprocessed_tokens_unchanged', 'gui_focus_services_modeled'))
    assert not host['full_gui_rendering_tested'] and not host['physical_ps3_tested']
    assert len(host['runs']) == 2
    for row in host['runs']:
        assert row['stdout'] == 'WP1400_MENU_FOCUS_HOST_PASS variant='+row['role']+' scenarios=22\n'
    result_dir = local_path(native['host_result']).parent
    for name in ('used-test-source.cpp', 'used-checker.py'):
        watch(result_dir/name)
    assert native['png_archive_sha256'] == '06ec1563650dafc8c75553040f7f3ba673a2463aaf30759755aea4bca163a580'
    assert native['png_archive'] in native['link_command']
    assert native['png_original_link_path'] not in native['link_command']
    isolated = ROOT/'artifacts/diagnostics/wp1400-menu-focus-isolated-nativepack-v1'
    boot = read(isolated/'boot-isolation.json')
    isolation = read(ROOT/'reports/renderer/wp1400-menu-focus-isolation-v1.json')
    assert isolation['passed'] and isolation['isolation_exact']
    assert isolation['native_identity_sha256'] == boot['native_identity_sha256'] == audit['native_identity_sha256']
    assert boot['native_audit_sha256'] == digest(audit_path) and boot['fresh_profile'] == 'OPENMWPS3-W1400'
    assert (isolation['replacement_strings'], isolation['executable_sections_unchanged']) == (152, 5)
    for line in watch(isolated/'SHA256SUMS').read_text().splitlines():
        value, path = line.split('  ', 1)
        watch(path, value)
    derived = read(ROOT/'reports/input/wp1400-native-tool-derivation-v1.json')
    assert derived['passed'] and len(derived['derivations']) == 8
    for row in derived['derivations']:
        text = watch(ROOT/row['source'], row['source_sha256']).read_text()
        for change in row['changes']:
            assert text.count(change['old']) == change['count']
            text = text.replace(change['old'], change['new'])
        assert watch(ROOT/row['output'], row['output_sha256']).read_bytes() == text.encode()
    session = watch(ROOT/'reports/renderer/wp1400-native-session-v1.out').read_text()
    assert 'SHARED_RPCS3_ACQUIRED project=OpenMW PS3 WP1400' in session
    assert 'WP1400_MENU_FOCUS_ISOLATION_RECHECK_PASS' in session
    assert 'SHARED_RPCS3_RELEASED project=OpenMW PS3 WP1400' in session
    assert session.index('SHARED_RPCS3_ACQUIRED') < session.index('WP1400_CONTROL_BEGIN')
    assert session.index('WP1400_MENU_FOCUS_ISOLATION_RECHECK_PASS') < session.index('SHARED_RPCS3_RELEASED')
    closure = read(ROOT/'reports/renderer/wp1400-native-closure-v1.json')
    assert all(closure[key] for key in ('passed', 'runner_stopped', 'no_rpcs3_process',
        'exclusive_lease_probe_passed', 'lock_file_retained'))
    assert (closure['session_id'], closure['exit_code'], closure['runner_pid']) == (87193, 0, 384)
    assert closure['isolated_eboot_sha256'] == digest(isolated/'EBOOT.BIN')
    package = ROOT/'artifacts/updates/wp1385-v2.47-controller-release/openmw-ps3-wp1385-v2.47-controller-release-update.gnpdrm.pkg'
    watch(package, '314c40f997e459d0ceda49128dfe0a51288d395862a63c92440b39d2f7086e02')
    for path in (ROOT/'tools').glob('*wp1400.py'):
        ast.parse(watch(path).read_text(), filename=str(path))
    watch(ROOT/'tests/input/menu_focus_wp1400.cpp')
    for path in (ROOT/'scripts').glob('*wp1400.sh'):
        watch(path)
    for name in ('wp1400-menu-focus.md', 'current-handoff.md'):
        watch(ROOT/'docs'/name)
    report = dict(work_package='WP-1400', candidate_sealed=True, native_game_compiled=True,
        native_link_passed=True, control_objects_reproduced=1, changed_objects=1, retained_other_objects=44,
        host_scenarios_per_variant=22, host_asan_ubsan=True, host_control_mismatch_reproduced=True,
        host_candidate_follows_actual_focus=True, class_layout_unchanged=True,
        desktop_preprocessed_tokens_unchanged=True, compiler_dependency_set_unchanged=True,
        native_audit=str(audit_path), native_audit_sha256=digest(audit_path),
        native_identity_sha256=audit['native_identity_sha256'], isolated_eboot_sha256=digest(isolated/'EBOOT.BIN'),
        latest_hardware_package_unchanged=True, shared_lease_released=True, native_session_closed=True,
        runtime_tested=False, physical_ps3_tested=False, hardware_freeze_resolved=False,
        full_goal_status='active', checked_files_sha256=checked)
    output.write_bytes((json.dumps(report, indent=2)+'\n').encode())
    print('WP1400_CANDIDATE_SEAL_PASS files='+str(len(checked))+' runtime_pending=1', flush=True)


if __name__ == '__main__':
    main()
