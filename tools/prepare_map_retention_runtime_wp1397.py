"""Freeze a menu-driven map-retention run of the audited WP1396 executable."""
import ast
import hashlib
import json
from pathlib import Path
import shutil

ROOT=Path(__file__).resolve().parents[1]

def digest(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    base=ROOT/'artifacts/diagnostics/wp1393-save-preview-payload-v1'
    assert digest(base/'PAYLOAD-SHA256SUMS')=='fdbc4a21b7d128b8f4f62821ad1f393a33eb7fb2d969218f0f3b8e30facd9314'
    original=json.loads((base/'result.json').read_bytes())
    isolated=ROOT/'artifacts/diagnostics/wp1396-map-restore-isolated-nativepack-v1'
    audit_path=ROOT/'reports/renderer/wp1396-map-restore-native-audit-v1.json'
    assert digest(audit_path)=='11c94a3d66508b474350ce8544b0636224856b6b07a88a820383661b5cd84489'
    audit=json.loads(audit_path.read_bytes())
    boot=json.loads((isolated/'boot-isolation.json').read_bytes())
    assert audit['verification_passed'] and audit['png_error_copy_bound_fixed']
    assert boot['native_audit_sha256']==digest(audit_path)
    assert audit['native_identity_sha256']==boot['native_identity_sha256']
    eboot='65f89e8f96fc4fb443e81514206ca7d5cf31476bc3db66b1ed8e8b0978a6227b'
    assert digest(isolated/'EBOOT.BIN')==eboot
    save=ROOT/'artifacts/diagnostics/wp1394-interior-preview-live-0001/stage/USRDIR/userdata/openmw/saves/1/Day_2___17_Last_Seed_5_p_m_.omwsave'
    assert digest(save)=='4f15461bc7a60291102bfc0bda98c5fd32096824338ef173b6d39caab3b6f416'
    output=ROOT/'artifacts/diagnostics/wp1397-map-retention-payload-v1'
    assert not output.exists()
    payload=[]; changed=[]
    for line in (base/'PAYLOAD-SHA256SUMS').read_text().splitlines():
        expected,name=line.split('  ./',1)
        relative=Path(name)
        assert not relative.is_absolute() and '..' not in relative.parts
        source=base/'stage'/relative
        assert digest(source)==expected
        if name=='USRDIR/EBOOT.BIN': source=isolated/'EBOOT.BIN'
        target=output/'stage'/relative
        target.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(source,target)
        value=digest(target); payload.append((value,name))
        if value!=expected: changed.append(name)
    assert len(payload)==398 and changed==['USRDIR/EBOOT.BIN']
    manifest=output/'PAYLOAD-SHA256SUMS'
    manifest.write_bytes(''.join(f'{h}  ./{n}\n' for h,n in payload).encode())
    result={k:original[k] for k in ('version','stage_files','sfo_sha256','passive_sentinel','config_sha256','config_bytes','settings_sha256')}
    result.update(work_package='WP-1397-MAP-RETENTION-RUNTIME',payload_manifest_sha256=digest(manifest),
        eboot_sha256=eboot,native_identity_sha256=audit['native_identity_sha256'],fresh_profile=boot['fresh_profile'],
        changed_payloads=changed,diagnostic_only=True,save_fixture=str(save),save_fixture_sha256=digest(save),
        save_fixture_bytes=save.stat().st_size,runtime_tested=False,hardware_package_promoted=False)
    (output/'result.json').write_bytes((json.dumps(result,indent=2)+'\n').encode())
    derivations=[]
    def derive(source,target,changes):
        text=(ROOT/source).read_text(); edits=[]
        for old,new,count in changes:
            actual=text.count(old)
            if count is None: count=actual
            assert count>0 and actual==count,(source,old,actual,count)
            text=text.replace(old,new); edits.append(dict(old=old,new=new,count=count))
        dest=ROOT/target
        assert not dest.exists(); dest.write_bytes(text.encode())
        if dest.suffix=='.py': ast.parse(text)
        derivations.append(dict(source=source,source_sha256=digest(ROOT/source),output=target,
            output_sha256=digest(dest),changes=edits))
    derive('scripts/wp1394-vgamepad-ui.py','scripts/wp1397-vgamepad-ui.py',[('WP1394','WP1397',None)])
    derive('tools/prepare_save_preview_selection_wp1393.py','tools/prepare_map_retention_selection_wp1397.py',[
        ('1392','1396',None)])
    runner=(ROOT/'scripts/run-interior-preview-rpcs3-wp1394.ps1').read_text()
    start=runner.index('    bounded_legacy_preview_decoded = ')
    end=runner.index('    no_legacy_screenshot_rejection = ',start)
    new_gates=r'''    interior_loaded = $tty -match 'Changing to interior'
    two_inplace_map_restores = [regex]::Matches($tty, 'GLOBAL_MAP_RESTORE schema=2 mode=inplace result=0 [^\r\n]*complete_decodes=2 [^\r\n]*width=954 height=864').Count -eq 2
    no_map_restore_failure = $tty -notmatch 'GLOBAL_MAP_RESTORE schema=2 mode=inplace result=[1-9]|GLOBAL_MAP_RESTORE_POLICY schema=1 [^\r\n]*skip_image=1|GLOBAL_MAP_RESTORE_POLICY schema=2 [^\r\n]*reject_full_decode=1'
'''
    # This run's completion contract is two saves and two loads. Capture admission
    # remains recorded independently; it is not the requirement being claimed.
    preview=r'''$preview = [ordered]@{
    admitted = $tty -match 'SAVE_PREVIEW_CAPTURE schema=1 source=1280x720 output=518x266 '
    captured = $tty -match 'SAVE_PREVIEW_IMAGE schema=1 width=518 height=266 captured=1'
    decoded = $tty -match 'SAVE_PREVIEW_DECODE schema=1 decoded=1 width=259 height=133 '
    skipped = $tty -match 'SAVE_SCREENSHOT_POLICY schema=1 [^\r\n]*skip=1'
}
'''
    derive('scripts/run-interior-preview-rpcs3-wp1394.ps1','scripts/run-map-retention-rpcs3-wp1397.ps1',[
        (runner[start:end],new_gates,1),('WP1394','WP1397',None),('WP-1394','WP-1397',None),
        ('wp1394-vgamepad-ui.py','wp1397-vgamepad-ui.py',None),
        ('wp1394-interior-preview-result.json','wp1397-map-retention-result.json',1),
        ('WP-1397-INTERIOR-PREVIEW-RPCS3','WP-1397-MAP-RETENTION-RPCS3',1),
        ('1392','1396',None),
        ('prepare_save_preview_selection_wp1393.py','prepare_map_retention_selection_wp1397.py',1),
        ('Day_2___17_Last_Seed_2_p_m_.omwsave','Day_2___17_Last_Seed_5_p_m_.omwsave',1),
        ("'MENU_ACTION schema=1 phase=click name=savegame').Count -eq 1", "'MENU_ACTION schema=1 phase=click name=savegame').Count -ge 2",1),
        ('ordinary_save_completed = [regex]::Matches($tty, "\'[^\\r\\n]+\' is saved in [0-9.]+ms").Count -eq 1',
         'ordinary_save_completed = [regex]::Matches($tty, "\'[^\\r\\n]+\' is saved in [0-9.]+ms").Count -eq 2',1),
        ("two_save_files = @(Get-ChildItem -LiteralPath (Split-Path -Parent $saveCopy) -Filter '*.omwsave').Count -eq 2",
         "three_save_files = @(Get-ChildItem -LiteralPath (Split-Path -Parent $saveCopy) -Filter '*.omwsave').Count -eq 3",1),
        ("$result = [ordered]@{ work_package='WP-1397-MAP-RETENTION-RPCS3';",
         preview+"$result = [ordered]@{ work_package='WP-1397-MAP-RETENTION-RPCS3';",1),
        ('retained_legacy_files=$legacy; elapsed_seconds=$base.elapsed_seconds;',
         'retained_legacy_files=$legacy; preview_observations=$preview; map_pixels_verified=$false; elapsed_seconds=$base.elapsed_seconds;',1),
        ('# The native session, interior transition and admitted preview capture are all required.',
         '# Native session and two map restores are required; closed save-pixel comparison is a separate gate.',1)])
    derived=ROOT/'reports/input/wp1397-map-retention-tool-derivation-v1.json'
    assert not derived.exists()
    derived.write_bytes((json.dumps(dict(work_package='WP-1397',derivations=derivations),indent=2)+'\n').encode())
    names=[r[k] for r in derivations for k in ('source','output')]+[
        'tools/prepare_map_retention_runtime_wp1397.py','scripts/run-native-session-rpcs3-wp1390.ps1',
        'scripts/invoke-shared-rpcs3.ps1','scripts/rpcs3-process-guard.ps1',
        'tools/send_pad_command_wp1370.py','tools/prepare_rpcs3_virtual_pad_profile.py',
        'tools/write_ps3_pregame_display_record_wp1209.py','reports/input/wp1397-map-retention-tool-derivation-v1.json',
        'reports/input/wp1396-completion-seal-v1.json','reports/renderer/wp1396-map-restore-isolation-v1.json']
    paths={str(ROOT/n) for n in names}|{str(p) for p in (manifest,output/'result.json',output/'stage/USRDIR/EBOOT.BIN',
        save,audit_path,isolated/'boot-isolation.json')}
    frozen=ROOT/'reports/input/wp1397-map-retention-inputs-v1.json'
    assert not frozen.exists()
    frozen.write_bytes((json.dumps({p:digest(p) for p in sorted(paths)},indent=2)+'\n').encode())
    print('WP1397_RUNTIME_PREPARED payloads=398 native_changes=0 frozen_inputs='+str(len(paths)))


if __name__=='__main__': main()
