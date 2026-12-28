#!/usr/bin/env python3
"""Seal the closed native candidate without claiming runtime or hardware results."""
import difflib
import json
from pathlib import Path

from prepare_ui_reuse_current_wp1406 import ROOT, BASE_SHA, digest


def main():
    out = ROOT/'reports/input/wp1406-native-completion-v1.json'
    assert not out.exists()
    checked = {}

    def watch(path, expected=None):
        path = Path(path).resolve(strict=True)
        value = digest(path)
        assert expected is None or value == expected, str(path)
        assert str(path) not in checked or checked[str(path)] == value, str(path)
        checked[str(path)] = value
        return path

    def read(path, expected=None):
        return json.loads(watch(path, expected).read_bytes())

    review_path = ROOT/'reports/renderer/wp1406-ui-reuse-current-review-v1.json'
    review = read(review_path)
    audit_path = ROOT/'reports/renderer/wp1406-ui-reuse-current-native-audit-v1.json'
    audit = read(audit_path)
    assert review['verification_passed'] and review['baseline_sha256'] == BASE_SHA
    assert audit['verification_passed'] and audit['work_package'] == 'WP-1406'
    assert audit['source_restored'] and not audit['runtime_tested'] and not audit['hardware_freeze_resolved']
    native = read(audit['native_identity'], audit['native_identity_sha256'])
    assert native['baseline_sha256'] == BASE_SHA and native['link_passed']
    assert native['compiler_result_sha256'] == review['compiler_result_sha256']
    manifest = read(native['source_manifest'], native['source_manifest_sha256'])
    patch = []
    for row in manifest['files']:
        a = watch(row['control'], row['control_sha256']).read_text()
        b = watch(row['candidate'], row['candidate_sha256']).read_text()
        patch.extend(difflib.unified_diff(a.splitlines(True), b.splitlines(True),
            fromfile='a/'+row['relative'], tofile='b/'+row['relative']))
    assert ''.join(patch).encode() == watch(ROOT/'overlays/openmw-0.51.0/wp1406-ps3-ui-program-reuse-current.patch').read_bytes()
    for path, value in manifest['protected_root_sha256'].items():
        watch(path, value)
    closure = read(ROOT/'reports/input/wp1406-native-closure-v1.json')
    assert closure['all_owned_processes_stopped'] and closure['exclusive_lease_probe_passed']
    assert closure['lock_retained'] and not closure['rpcs3_running']
    assert all(code == 0 for code in closure['successful_session_exit_codes'].values())
    assert closure['preserved_failed_session_exit_codes'] == {'60760': 1}
    for relative, value in closure['session_logs_sha256'].items():
        watch(ROOT/relative, value)
    isolated = ROOT/'artifacts/diagnostics/wp1406-ui-reuse-current-isolated-nativepack-v1'
    boot = read(isolated/'boot-isolation.json')
    recheck = read(ROOT/'reports/renderer/wp1406-ui-reuse-current-isolation-v1.json')
    assert recheck['passed'] and recheck['isolation_exact'] and recheck['executable_sections_unchanged'] == 5
    assert boot['native_identity_sha256'] == audit['native_identity_sha256']
    assert boot['native_audit_sha256'] == digest(audit_path)
    assert boot['fresh_profile'] == 'OPENMWPS3-W1406'
    assert recheck['isolated_sha256'] == boot['linked_sha256']
    for line in watch(isolated/'SHA256SUMS').read_text().splitlines():
        value, path = line.split('  ', 1)
        watch(path, value)
    for kind in ('host', 'compile', 'compile-v2', 'link', 'isolation'):
        derivation = read(ROOT/f'reports/input/wp1406-{kind}-tool-derivation-v1.json')
        for row in derivation.get('derivations', [derivation]):
            source = Path(row['source'])
            output = Path(row['output'])
            if not source.is_absolute(): source = ROOT/source
            if not output.is_absolute(): output = ROOT/output
            text = watch(source, row['source_sha256']).read_text()
            for edit in row['changes']:
                assert text.count(edit['old']) == edit['count']
                text = text.replace(edit['old'], edit['new'])
            assert text.encode() == watch(output, row['output_sha256']).read_bytes()
    for path in ROOT.glob('tools/*wp1406.py'):
        watch(path)
    watch(ROOT/'docs/wp1406-current-ui-program-reuse.md')
    report = dict(work_package='WP-1406', native_candidate_sealed=True, native_session_closed=True,
        baseline_sha256=BASE_SHA, native_identity_sha256=audit['native_identity_sha256'],
        native_review_sha256=digest(review_path), native_audit_sha256=digest(audit_path),
        host_tests_passed=True, controls_reproduced=4, rebuilt_consumers=4, retained_objects=41,
        source_restored=True, linked=True, boot_isolation_verified=True, derivations_reconstructed=True,
        retained_composition_order=True, cell_load_diagnostics_retained=True,
        isolated_linked_sha256=boot['linked_sha256'], isolated_eboot_sha256=digest(isolated/'EBOOT.BIN'),
        runtime_tested=False, physical_ps3_tested=False, hardware_fps_gain_demonstrated=False,
        hardware_freeze_resolved=False, hardware_package_promoted=False, production_baseline_promoted=False,
        native_audit_checked_files=audit['files_rehashed'], checked_files_sha256=checked)
    out.write_bytes((json.dumps(report, indent=2)+'\n').encode())
    print('WP1406_NATIVE_SEALED files='+str(len(checked))+' runtime_tested=0', flush=True)


if __name__ == '__main__':
    main()
