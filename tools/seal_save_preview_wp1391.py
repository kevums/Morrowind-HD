"""Verify the WP1391 candidate sources and tests without claiming game validation."""
import ast
import difflib
import hashlib
import json
from pathlib import Path

from prepare_save_preview_wp1391 import ROOT, transform


def path_of(value):
    if str(ROOT).startswith('/mnt/'):
        return Path(value)
    if value.startswith('/mnt/f/'):
        return Path('F:/'+value[7:])
    if value.startswith('/'):
        return Path('//wsl.localhost/Ubuntu-24.04'+value)
    return Path(value)


def main():
    checked = {}
    def watch(path, expected=None):
        path = path_of(str(path))
        raw = path.read_bytes(); value = hashlib.sha256(raw).hexdigest()
        assert expected is None or value == expected, str(path)
        checked[str(path)] = value
        return raw
    def obj(path): return json.loads(watch(path))
    manifest_path = ROOT/'artifacts/diagnostics/wp1391-save-preview-source-v1/source-manifest.json'
    manifest = obj(manifest_path)
    assert len(manifest['files']) == 5
    audit = json.loads(watch(manifest['baseline_audit'],manifest['baseline_audit_sha256']))
    assert audit['verification_passed'] and audit['native_identity_sha256'] == '4605fbdc59bb834e79f835cf815e5f088e2a3d3b6f5566389de9dec69ea63f28'
    patches = {'native':[], 'engine':[]}
    for row in manifest['files']:
        watch(row['original'],row['original_sha256'])
        before = watch(row['control'],row['control_sha256']).decode()
        after = watch(row['candidate'],row['candidate_sha256']).decode()
        assert transform(row['relative'],before) == after
        assert row['original_sha256'] == audit['checked_files_sha256'][row['original']]
        bucket = 'native' if row['relative'].startswith('platform/') else 'engine'
        patches[bucket].append(''.join(difflib.unified_diff(before.splitlines(True),after.splitlines(True),
            fromfile='a/'+row['relative'],tofile='b/'+row['relative'])))
        actual = ('/mnt/f/DEV/OpenMW PS3/openmw-ps3/' if bucket == 'native' else
            '/home/kevums/.cache/openmw-ps3/wp410-configure-through-icu-v2/source/')+row['relative']
        watch(actual,audit['checked_files_sha256'][actual])
    for bucket,name in [('native','wp1391-ps3-save-preview-rsx.patch'),('engine','wp1391-ps3-save-preview.patch')]:
        assert watch(ROOT/'overlays/openmw-0.51.0'/name).decode() == ''.join(patches[bucket])
    host = obj(ROOT/'reports/input/wp1391-save-preview-host-v1.json')
    for key in ('helper_tests_passed','asan_ubsan_passed','actual_capture_body_tested',
                'actual_dialog_body_tested','native_headers_compiled'):
        assert host[key]
    assert len(host['desktop_preprocessed_engine_sources_unchanged']) == 3
    assert not host['native_game_compiled'] and not host['runtime_tested']
    for path,value in host['checked_files_sha256'].items(): watch(path,value)
    wp1390 = obj(ROOT/'reports/input/wp1390-full-route-review-v1.json')
    for name in ('result.json','wp1390-full-route-result.json','TTY.log'):
        path = ROOT/'reports/runtime/wp1390-full-route-0001'/name
        logical = 'F:\\DEV\\OpenMW PS3\\openmw-ps3\\reports\\runtime\\wp1390-full-route-0001\\'+name
        watch(path,wp1390['checked_files_sha256'][logical])
    package = ROOT/'artifacts/updates/wp1385-v2.47-controller-release/openmw-ps3-wp1385-v2.47-controller-release-update.gnpdrm.pkg'
    watch(package,'314c40f997e459d0ceda49128dfe0a51288d395862a63c92440b39d2f7086e02')
    for path in (ROOT/'tools').glob('*wp1391*.py'):
        ast.parse(watch(path).decode(),filename=str(path))
    for name in ('wp1391-bounded-save-preview.md','current-handoff.md'):
        watch(ROOT/'docs'/name)
    report = dict(work_package='WP-1391',candidate_sealed=True,
        source_derivation_verified=True,root_and_shared_sources_unchanged=True,
        actual_capture_and_dialog_host_tests_passed=True,native_headers_compiled=True,
        native_game_compiled=False,runtime_tested=False,hardware_freeze_resolved=False,
        latest_hardware_package_unchanged=True,original_wp1390_failure_preserved=True,
        full_goal_status='active',checked_files_sha256=checked)
    output = ROOT/'reports/input/wp1391-completion-seal-v1.json'
    assert not output.exists()
    output.write_bytes((json.dumps(report,indent=2)+'\n').encode())
    print('WP1391_CANDIDATE_SEAL_PASS files='+str(len(checked))+' native_game_build_and_runtime_pending=1')


if __name__ == '__main__':
    main()
