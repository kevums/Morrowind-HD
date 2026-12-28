"""Close the full composition candidate build without claiming runtime acceptance."""
import json
from pathlib import Path

from prepare_composition_order_wp1403 import ROOT, BASE, BASE_SHA, digest


def main():
    out=ROOT/'reports/input/wp1403-native-completion-seal-v1.json'; assert not out.exists()
    checked={}
    def watch(path, expected=None):
        path=Path(path).resolve(strict=True); value=digest(path)
        assert expected is None or value==expected,str(path)
        assert str(path) not in checked or checked[str(path)]==value,str(path)
        checked[str(path)]=value
        return path
    def read(path, expected=None): return json.loads(watch(path,expected).read_bytes())
    directory=ROOT/'artifacts/diagnostics/wp1403-composition-order-nativepack-v1'
    isolated=ROOT/'artifacts/diagnostics/wp1403-composition-order-isolated-nativepack-v1'
    audit_path=ROOT/'reports/renderer/wp1403-composition-order-native-audit-v1.json'
    audit=read(audit_path); native=read(directory/'candidate-identity.json')
    base=read(BASE,BASE_SHA)
    assert audit['verification_passed'] and audit['composition_patch_before_bind']
    assert audit['cell_load_diagnostics_retained'] and not audit['hardware_freeze_resolved']
    assert native['baseline_sha256']==BASE_SHA and native['link_passed']
    assert audit['native_identity_sha256']==digest(directory/'candidate-identity.json')
    assert (native['rebuilt_game_objects'],native['retained_game_objects'])==(1,44)
    assert native['source_restored'] and native['inputs_unchanged'] and not native['changed_inputs']
    assert native['png_archive_sha256']=='06ec1563650dafc8c75553040f7f3ba673a2463aaf30759755aea4bca163a580'
    assert native['engine_applied_copies']==base['engine_applied_copies']
    # The just-completed native audit already rehashed its dependency closure.
    # Seal that report and the final artifacts instead of repeating that scan.
    assert audit['files_rehashed']==len(audit['checked_files_sha256'])
    boot=read(isolated/'boot-isolation.json')
    isolation=read(ROOT/'reports/renderer/wp1403-composition-order-isolation-v1.json')
    assert boot['native_audit_sha256']==digest(audit_path)
    assert boot['native_identity_sha256']==isolation['native_identity_sha256']==audit['native_identity_sha256']
    assert boot['fresh_profile']=='OPENMWPS3-W1403'
    assert isolation['passed'] and isolation['isolation_exact'] and isolation['executable_sections_unchanged']==5
    for row in watch(isolated/'SHA256SUMS').read_text().splitlines():
        expected,name=row.split('  ',1); watch(name,expected)
    elf=isolated/'openmw-wp1403-runtime-linked.elf'
    data=elf.read_bytes()
    for name in ('w1372_rsx_wait_trace','w1374_gpu_progress','w1375_new_game_trace','w1402_cell_load_trace'):
        assert ('/dev_hdd0/tmp/openmw_ps3_'+name+'.txt').encode()+b'\0' in data
    review=read(ROOT/'reports/renderer/wp1403-composition-order-review-v1.json',
        '2a25f44750284ddf50ec01b1204682869f910eba1c1402529561ce9f2b8e7667')
    assert review['verification_passed'] and review['source_manifest_sha256']==native['source_manifest_sha256']
    derived=read(ROOT/'reports/input/wp1403-link-tool-derivation-v1.json')
    for row in derived['derivations']:
        source=watch(ROOT/row['source'],row['source_sha256'])
        destination=watch(ROOT/row['output'],row['output_sha256'])
        text=source.read_text()
        for change in row['changes']:
            assert text.count(change['old'])==change['count']
            text=text.replace(change['old'],change['new'])
        assert destination.read_bytes()==text.encode()
    closure=read(ROOT/'reports/renderer/wp1403-native-link-closure-v1.json')
    assert closure['native_exit_code']==0 and closure['runner_stopped'] and closure['lease_probe_passed']
    assert not closure['rpcs3_running'] and closure['runner_pid']==41204
    log=watch(ROOT/'reports/renderer/wp1403-native-link-session-v1.out',closure['session_log_sha256'])
    text=log.read_bytes().replace(b'\0',b'').decode('utf-8',errors='replace')
    for marker in ('WP1403_LINK_PASS','PS3_INLINE_SAVRES_PASS','WP1403_NATIVE_AUDIT_PASS',
        'WP1403_RUNTIME_ISOLATION_PASS','WP1403_COMPOSITION_ORDER_ISOLATION_RECHECK_PASS',
        'SHARED_RPCS3_RELEASED project=OpenMW PS3 runner_pid=41204'):
        assert marker in text,marker
    watch(__file__); watch(ROOT/'scripts/finalize-composition-order-wp1403.sh')
    result=dict(work_package='WP-1403',candidate_sealed=True,native_session_closed=True,
        native_identity_sha256=audit['native_identity_sha256'],native_audit_sha256=digest(audit_path),
        isolated_eboot_sha256=digest(isolated/'EBOOT.BIN'),isolated_linked_sha256=digest(elf),
        host_tests_passed=True,composition_patch_before_bind=True,cell_load_diagnostics_retained=True,
        source_restored=True,derivation_reconstructed=True,changed_objects=1,retained_other_objects=44,
        linked=True,boot_isolation_verified=True,native_audit_checked_files=audit['files_rehashed'],
        runtime_tested=False,physical_ps3_tested=False,
        hardware_freeze_resolved=False,hardware_package_promoted=False,checked_files_sha256=checked)
    out.write_bytes((json.dumps(result,indent=2)+'\n').encode())
    print('WP1403_NATIVE_SEALED files='+str(len(checked))+' eboot='+result['isolated_eboot_sha256'],flush=True)


if __name__=='__main__': main()
