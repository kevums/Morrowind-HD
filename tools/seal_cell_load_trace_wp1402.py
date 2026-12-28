"""Seal a closed WP1402 native build without asserting runtime or hardware success."""
import json
from pathlib import Path

from prepare_cell_load_trace_wp1402 import ROOT, BASE_SHA, digest


def main():
    out=ROOT/'reports/input/wp1402-completion-seal-v1.json'; assert not out.exists()
    checked={}
    def read(path):
        checked[str(path)]=digest(path)
        return json.loads(path.read_bytes())
    directory=ROOT/'artifacts/diagnostics/wp1402-cell-load-trace-nativepack-v1'
    isolated=ROOT/'artifacts/diagnostics/wp1402-cell-load-trace-isolated-nativepack-v1'
    audit_path=ROOT/'reports/renderer/wp1402-cell-load-trace-native-audit-v1.json'
    audit=read(audit_path); native=read(directory/'candidate-identity.json')
    assert audit['verification_passed'] and audit['bounded_cell_load_diagnostics']
    assert native['baseline_sha256']==BASE_SHA and native['link_passed']
    assert audit['native_identity_sha256']==digest(directory/'candidate-identity.json')
    assert (native['rebuilt_game_objects'],native['retained_game_objects'])==(1,44)
    assert native['source_restored'] and native['inputs_unchanged'] and not native['changed_inputs']
    assert native['png_archive_sha256']=='06ec1563650dafc8c75553040f7f3ba673a2463aaf30759755aea4bca163a580'
    boot=read(isolated/'boot-isolation.json')
    isolation=read(ROOT/'reports/renderer/wp1402-cell-load-trace-isolation-v1.json')
    assert boot['native_audit_sha256']==digest(audit_path)
    assert boot['native_identity_sha256']==isolation['native_identity_sha256']==audit['native_identity_sha256']
    assert boot['fresh_profile']=='OPENMWPS3-W1402'
    assert isolation['passed'] and isolation['isolation_exact'] and isolation['executable_sections_unchanged']==5
    for row in (isolated/'SHA256SUMS').read_text().splitlines():
        expected,name=row.split('  ',1); assert digest(name)==expected; checked[name]=expected
    host=read(ROOT/'artifacts/diagnostics/wp1402-cell-load-trace-host-v1/result.json')
    assert all(host[k] for k in ('host_tests_passed','asan_ubsan','actual_trace_writer_tested',
        'bounded_first_interior_trace','original_operations_retained','desktop_preprocessed_tokens_unchanged'))
    for name,expected in host['checked_files_sha256'].items():
        assert digest(name)==expected,name
        checked[name]=expected
    derived=read(ROOT/'reports/input/wp1402-native-tool-derivation-v1.json')
    for row in derived['derivations']:
        source=ROOT/row['source']; destination=ROOT/row['output']
        assert digest(source)==row['source_sha256'] and digest(destination)==row['output_sha256']
        text=source.read_text()
        for change in row['changes']:
            assert text.count(change['old'])==change['count']
            text=text.replace(change['old'],change['new'])
        assert destination.read_bytes()==text.encode()
        checked[str(source)]=digest(source); checked[str(destination)]=digest(destination)
    closure=read(ROOT/'reports/renderer/wp1402-native-closure-v1.json')
    assert closure['native_exit_code']==0 and closure['runner_stopped'] and closure['lease_probe_passed']
    assert not closure['rpcs3_running']
    log=ROOT/'reports/renderer/wp1402-native-session-v1.out'
    text=log.read_bytes().replace(b'\0',b'').decode('utf-8',errors='replace')
    assert all(marker in text for marker in ('WP1402_CONTROL_PASS','WP1402_NATIVE_OBJECTS_PASS',
        'WP1402_LINK_PASS','WP1402_NATIVE_AUDIT_PASS','WP1402_CELL_LOAD_TRACE_ISOLATION_RECHECK_PASS'))
    checked[str(log)]=digest(log); checked[__file__]=digest(__file__)
    result=dict(work_package='WP-1402',candidate_sealed=True,native_session_closed=True,
        native_identity_sha256=audit['native_identity_sha256'],native_audit_sha256=digest(audit_path),
        isolated_eboot_sha256=digest(isolated/'EBOOT.BIN'),
        host_tests_passed=True,first_interior_trace_bounded=True,existing_loader_operations_retained=True,
        changed_objects=1,retained_other_objects=44,runtime_tested=False,physical_ps3_tested=False,
        hardware_freeze_resolved=False,checked_files_sha256=checked)
    out.write_bytes((json.dumps(result,indent=2)+'\n').encode())
    print('WP1402_NATIVE_SEALED eboot='+result['isolated_eboot_sha256'])


if __name__=='__main__': main()
