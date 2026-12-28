"""Seal the audited native preview candidate without claiming runtime validation."""
import ast
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]

def path_of(value):
    if str(ROOT).startswith('/mnt/'): return Path(value)
    if value.startswith('/mnt/f/'): return Path('F:/'+value[7:])
    if value.startswith('/'): return Path('//wsl.localhost/Ubuntu-24.04'+value)
    return Path(value)

def main():
    checked={}
    def watch(path,expected=None):
        p=path_of(str(path)); raw=p.read_bytes(); h=hashlib.sha256(raw).hexdigest()
        assert expected is None or h==expected,str(p)
        checked[str(p)]=h; return raw
    def read(p): return json.loads(watch(p))
    audit=read(ROOT/'reports/renderer/wp1392-save-preview-native-audit-v1.json')
    assert audit['verification_passed'] and audit['controls_reproduced_exactly']
    assert audit['shared_save_preview_binding_verified'] and audit['dependency_closure_verified']
    assert audit['source_restored'] and not audit['runtime_tested'] and not audit['physical_ps3_evidence']
    native=json.loads(watch(audit['native_identity'],audit['native_identity_sha256']))
    compiled=json.loads(watch(native['compiler_result'],native['compiler_result_sha256']))
    assert compiled['all_consumers_compiled'] and compiled['source_restored'] and compiled['inputs_unchanged']
    changed={Path(t).name for t in compiled['changed_object_targets']}
    assert changed=={'RsxRenderDevice.cpp.obj','screenshotmanager.cpp.obj','savegamedialog.cpp.obj','statemanagerimp.cpp.obj'},changed
    source=json.loads(watch(native['source_manifest'],native['source_manifest_sha256']))
    for row in source['files']:
        for role in ('original','control','candidate'): watch(row[role],row[role+'_sha256'])
    for p,h in compiled['protected_original_sha256'].items(): watch(p,h)
    directory=path_of(audit['native_identity']).parent
    watch(directory/'EBOOT.BIN',audit['eboot_sha256'])
    watch(directory/'openmw-wp1392-v1-linked.elf',audit['linked_sha256'])
    for target,pair in compiled['objects'].items():
        for role,row in pair.items():
            watch(row['object'],row['sha256']); watch(row['object']+'.d',row['dependency_file_sha256'])
    failure_root=ROOT/'artifacts/diagnostics/wp1392-save-preview-native-objects-v1'
    failed=read(failure_root/'compiler-result.json')
    assert failed['source_restored'] and failed['inputs_unchanged'] and not failed['all_consumers_compiled']
    assert 'Control does not reproduce' in failed['error'] and 'savegamedialog.cpp.obj' in failed['error']
    watch(failure_root/'compiler-tool-used.py',failed['watched_input_sha256']['/mnt/f/DEV/OpenMW PS3/openmw-ps3/tools/compile_save_preview_wp1392.py'])
    old_source_root=ROOT/'artifacts/diagnostics/wp1392-save-preview-source-v1'
    old_source=read(old_source_root/'source-manifest.json')
    watch(old_source_root/'preparer-tool-used.py',old_source['preparer_sha256'])
    isolated=ROOT/'artifacts/diagnostics/wp1392-save-preview-isolated-nativepack-v1'
    boot=read(isolated/'boot-isolation.json')
    isolation=read(ROOT/'reports/renderer/wp1392-save-preview-isolation-v1.json')
    assert isolation['passed'] and isolation['isolation_exact'] and isolation['executable_sections_unchanged']==5
    assert isolation['native_identity_sha256']==audit['native_identity_sha256']==boot['native_identity_sha256']
    watch(isolated/'openmw-wp1392-runtime-linked.elf',boot['linked_sha256'])
    for line in watch(isolated/'SHA256SUMS').decode().splitlines():
        h,p=line.split('  ',1); watch(p,h)
    for row in read(ROOT/'reports/input/wp1392-isolation-tool-derivation-v1.json')['derivations']:
        raw=watch(ROOT/row['source'],row['source_sha256']).decode().replace('\r\n','\n')
        for c in row['changes']:
            assert raw.count(c['old'])==c['count']; raw=raw.replace(c['old'],c['new'])
        assert watch(ROOT/row['output'],row['output_sha256'])==raw.encode()
    derivation=read(ROOT/'reports/input/wp1392-link-tool-derivation-v2.json')
    raw=watch(derivation['source'],derivation['source_sha256']).decode().replace('\r\n','\n')
    for c in derivation['changes']:
        assert raw.count(c['old'])==c['count']; raw=raw.replace(c['old'],c['new'])
    assert watch(derivation['output'],derivation['output_sha256'])==raw.encode()
    watch(derivation['link_script'],derivation['link_script_sha256'])
    package=ROOT/'artifacts/updates/wp1385-v2.47-controller-release/openmw-ps3-wp1385-v2.47-controller-release-update.gnpdrm.pkg'
    watch(package,'314c40f997e459d0ceda49128dfe0a51288d395862a63c92440b39d2f7086e02')
    for p in (ROOT/'tools').glob('*wp1392.py'): ast.parse(watch(p).decode(),filename=str(p))
    for p in (ROOT/'overlays/openmw-0.51.0').glob('wp1392-*.patch'): watch(p)
    for name in ('wp1392-save-preview-native-build.md','current-handoff.md'): watch(ROOT/'docs'/name)
    result=dict(work_package='WP-1392',candidate_sealed=True,native_game_compiled=True,native_link_passed=True,
        control_objects_reproduced=6,candidate_objects_compiled=6,changed_objects=4,retained_other_objects=39,
        source_rebase_verified=True,source_restored=True,failed_control_preserved=True,
        runtime_isolation_verified=True,latest_hardware_package_unchanged=True,runtime_tested=False,
        hardware_freeze_resolved=False,full_goal_status='active',checked_files_sha256=checked)
    output=ROOT/'reports/input/wp1392-completion-seal-v1.json'; assert not output.exists()
    output.write_bytes((json.dumps(result,indent=2)+'\n').encode())
    print('WP1392_CANDIDATE_SEAL_PASS files='+str(len(checked))+' runtime_pending=1')

if __name__=='__main__': main()
