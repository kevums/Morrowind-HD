"""Seal the native preview candidate without claiming runtime or hardware success."""
import ast
import json
from pathlib import Path

from prepare_save_preview_lifetime_wp1398 import ROOT, digest, BASE_SHA, TARGETS, transform
from check_map_save_memory_wp1395 import local_path


def main():
    output=ROOT/'reports/input/wp1398-completion-seal-v1.json'
    assert not output.exists()
    checked={}
    def watch(value,expected=None):
        p=local_path(str(value)).resolve(strict=True); h=digest(p)
        assert expected is None or expected==h,str(p)
        assert str(p) not in checked or checked[str(p)]==h,str(p)
        checked[str(p)]=h
        return p
    def read(value,expected=None): return json.loads(watch(value,expected).read_bytes())
    audit_path=ROOT/'reports/renderer/wp1398-save-preview-lifetime-native-audit-v1.json'
    audit=read(audit_path)
    assert all(audit[k] for k in ('verification_passed','controls_reproduced_exactly','source_restored',
        'dependency_closure_verified','candidate_capture_without_existing_tile_in_host','encode_phase_rechecked',
        'png_error_copy_bound_fixed'))
    assert not any(audit[k] for k in ('runtime_tested','physical_ps3_evidence','hardware_freeze_resolved',
        'hardware_package_promoted','production_baseline_promoted'))
    # The just-completed independent audit rehashed the dependency closure.
    # Freeze that report and this checkpoint's outputs, without another full
    # read of every historical compiler archive.
    native=read(audit['native_identity'],audit['native_identity_sha256'])
    assert native['baseline_sha256']==BASE_SHA and native['link_passed']
    assert native['rebuilt_game_objects']==2 and native['retained_game_objects']==43
    compiled=read(native['compiler_result'],native['compiler_result_sha256'])
    assert native['units']==compiled['units'] and set(compiled['objects'])==set(TARGETS)
    source=read(native['source_manifest'],native['source_manifest_sha256'])
    assert source['reserve_bytes']==8388608 and source['new_capture_tile_bytes']==1048576
    assert source['encode_allowance_bytes']==2097152 and not source['reserve_changed']
    for row in source['files']:
        before=watch(row['control'],row['control_sha256']).read_text()
        after=watch(row['candidate'],row['candidate_sha256']).read_text()
        assert transform(row['relative'],before)==after
    for row in source['patches']: watch(row['path'],row['sha256'])
    host=read(native['host_result'],native['host_result_sha256'])
    assert all(host[k] for k in ('host_tests_passed','asan_ubsan','actual_capture_and_write_bodies_tested',
        'real_osg_jpeg_writer','candidate_capture_without_existing_tile','control_reproduces_observed_rejection',
        'desktop_preprocessed_tokens_unchanged'))
    result_dir=local_path(native['host_result']).parent
    for name in ('used-test-source.cpp','used-checker.py'): watch(result_dir/name)
    assert 'encoder_tracked_peak=1242562' in host['compiler_runs'][1]['stdout']
    assert native['png_archive_sha256']=='06ec1563650dafc8c75553040f7f3ba673a2463aaf30759755aea4bca163a580'
    assert native['png_archive'] in native['link_command'] and native['png_original_link_path'] not in native['link_command']
    isolated=ROOT/'artifacts/diagnostics/wp1398-save-preview-lifetime-isolated-nativepack-v1'
    boot=read(isolated/'boot-isolation.json')
    isolation=read(ROOT/'reports/renderer/wp1398-save-preview-lifetime-isolation-v1.json')
    assert isolation['passed'] and isolation['isolation_exact']
    assert isolation['native_identity_sha256']==boot['native_identity_sha256']==audit['native_identity_sha256']
    assert boot['native_audit_sha256']==digest(audit_path) and boot['fresh_profile']=='OPENMWPS3-W1398'
    assert isolation['replacement_strings']==152 and isolation['executable_sections_unchanged']==5
    for line in watch(isolated/'SHA256SUMS').read_text().splitlines():
        h,p=line.split('  ',1); watch(p,h)
    derived=read(ROOT/'reports/input/wp1398-native-tool-derivation-v1.json')
    for row in derived['derivations']:
        text=watch(ROOT/row['source'],row['source_sha256']).read_text()
        for change in row['changes']:
            assert text.count(change['old'])==change['count']
            text=text.replace(change['old'],change['new'])
        assert watch(ROOT/row['output'],row['output_sha256']).read_bytes()==text.encode()
    # Failed harness attempts are retained as failures, with their used sources.
    attempts=[]
    for number in (1,2):
        directory=ROOT/f'artifacts/diagnostics/wp1398-save-preview-lifetime-host-v{number}'
        for name in ('used-test-source.cpp','used-checker.py'): watch(directory/name)
        paths=list(directory.glob('*/stderr.txt'))+list(directory.glob('*/stdout.txt'))
        attempts.append(dict(attempt=number,files={str(p):digest(watch(p)) for p in paths},
            result='harness allocator mismatch' if number==1 else 'Python image module unavailable after C++ tests passed'))
    assert 'alloc-dealloc-mismatch' in (ROOT/'artifacts/diagnostics/wp1398-save-preview-lifetime-host-v1/control/stderr.txt').read_text()
    package=ROOT/'artifacts/updates/wp1385-v2.47-controller-release/openmw-ps3-wp1385-v2.47-controller-release-update.gnpdrm.pkg'
    watch(package,'314c40f997e459d0ceda49128dfe0a51288d395862a63c92440b39d2f7086e02')
    for p in (ROOT/'tools').glob('*wp1398.py'): ast.parse(watch(p).read_text(),filename=str(p))
    watch(ROOT/'tests/renderer/save_preview_lifetime_wp1398.cpp')
    for name in ('wp1398-save-preview-lifetime.md','current-handoff.md'): watch(ROOT/'docs'/name)
    report=dict(work_package='WP-1398',candidate_sealed=True,native_game_compiled=True,native_link_passed=True,
        control_objects_reproduced=2,changed_objects=2,retained_other_objects=43,reserve_bytes=8388608,
        capture_allowance_bytes=1048576,encode_allowance_bytes=2097152,host_encoder_tracked_peak_bytes=1242562,
        host_asan_ubsan=True,host_without_existing_tile_pass=True,host_control_rejection_reproduced=True,
        native_audit=str(audit_path),native_audit_sha256=digest(audit_path),
        native_identity_sha256=audit['native_identity_sha256'],isolated_eboot_sha256=digest(isolated/'EBOOT.BIN'),
        preserved_failed_attempts=attempts,latest_hardware_package_unchanged=True,
        runtime_tested=False,physical_ps3_tested=False,hardware_freeze_resolved=False,full_goal_status='active',
        checked_files_sha256=checked)
    output.write_bytes((json.dumps(report,indent=2)+'\n').encode())
    print('WP1398_CANDIDATE_SEAL_PASS files='+str(len(checked))+' runtime_pending=1',flush=True)


if __name__=='__main__': main()
