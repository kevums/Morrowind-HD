"""Freeze an ordinary save/reload preview test using the audited WP1398 image."""
import ast
import hashlib
import json
import os
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
def digest(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    base=ROOT/'artifacts/diagnostics/wp1397-map-retention-payload-v1'
    assert digest(base/'PAYLOAD-SHA256SUMS')=='a4caed2e57fc201ced9fc5829c41c18e5204ed25e6b97bd309408428fe6fd80e'
    original=json.loads((base/'result.json').read_bytes())
    isolated=ROOT/'artifacts/diagnostics/wp1398-save-preview-lifetime-isolated-nativepack-v1'
    audit_path=ROOT/'reports/renderer/wp1398-save-preview-lifetime-native-audit-v1.json'
    assert digest(audit_path)=='491410f0ed33cd00a0f177265162c0428bea7124eb3ebac75f34a131bafa8d88'
    audit=json.loads(audit_path.read_bytes()); boot=json.loads((isolated/'boot-isolation.json').read_bytes())
    assert audit['verification_passed'] and audit['png_error_copy_bound_fixed']
    assert boot['native_audit_sha256']==digest(audit_path)
    assert audit['native_identity_sha256']==boot['native_identity_sha256']
    eboot='7ae4d55a24c498e955c043fb2420dfae0dd1c0a3daa8941ff55716ed5f1446af'
    assert digest(isolated/'EBOOT.BIN')==eboot
    save=Path(original['save_fixture'])
    assert digest(save)=='4f15461bc7a60291102bfc0bda98c5fd32096824338ef173b6d39caab3b6f416'
    output=ROOT/'artifacts/diagnostics/wp1399-save-preview-roundtrip-payload-v1'
    assert not output.exists()
    payload=[]; changed=[]
    for line in (base/'PAYLOAD-SHA256SUMS').read_text().splitlines():
        expected,name=line.split('  ./',1); relative=Path(name)
        assert not relative.is_absolute() and '..' not in relative.parts
        source=base/'stage'/relative; assert digest(source)==expected
        if name=='USRDIR/EBOOT.BIN': source=isolated/'EBOOT.BIN'
        target=output/'stage'/relative; target.parent.mkdir(parents=True,exist_ok=True)
        # Payloads are immutable. The runner makes separate writable runtime
        # copies, so retain these inputs as hard links without duplicating assets.
        os.link(source,target)
        assert os.path.samefile(source,target)
        value=digest(target); payload.append((value,name))
        if value!=expected: changed.append(name)
    assert len(payload)==398 and changed==['USRDIR/EBOOT.BIN']
    manifest=output/'PAYLOAD-SHA256SUMS'
    manifest.write_bytes(''.join(f'{h}  ./{n}\n' for h,n in payload).encode())
    result={k:original[k] for k in ('version','stage_files','sfo_sha256','passive_sentinel','config_sha256','config_bytes','settings_sha256')}
    result.update(work_package='WP-1399-SAVE-PREVIEW-ROUNDTRIP-RUNTIME',payload_manifest_sha256=digest(manifest),
        eboot_sha256=eboot,native_identity_sha256=audit['native_identity_sha256'],fresh_profile=boot['fresh_profile'],
        changed_payloads=changed,diagnostic_only=True,save_fixture=str(save),save_fixture_sha256=digest(save),
        save_fixture_bytes=save.stat().st_size,immutable_payloads_hardlinked=True,
        runtime_tested=False,hardware_package_promoted=False)
    (output/'result.json').write_bytes((json.dumps(result,indent=2)+'\n').encode())
    derivations=[]
    def derive(source,target,changes):
        text=(ROOT/source).read_text(); edits=[]
        for old,new in changes:
            count=text.count(old); assert count,(source,old)
            text=text.replace(old,new); edits.append(dict(old=old,new=new,count=count))
        dest=ROOT/target; assert not dest.exists(); dest.write_bytes(text.encode())
        if dest.suffix=='.py': ast.parse(text)
        derivations.append(dict(source=source,source_sha256=digest(ROOT/source),output=target,
            output_sha256=digest(dest),changes=edits))
    derive('scripts/wp1397-vgamepad-ui.py','scripts/wp1399-vgamepad-ui.py',[('WP1397','WP1399')])
    derive('tools/prepare_map_retention_selection_wp1397.py','tools/prepare_save_preview_selection_wp1399.py',[('1396','1398')])
    extra_gates=r'''    two_preview_captures = [regex]::Matches($tty, 'SAVE_PREVIEW_CAPTURE schema=1 source=1280x720 output=518x266 left_eye=0 completed=1 ').Count -eq 2
    two_preview_images = [regex]::Matches($tty, 'SAVE_PREVIEW_IMAGE schema=1 width=518 height=266 captured=1').Count -eq 2
    two_encoding_admissions = [regex]::Matches($tty, 'SAVE_PREVIEW_MEMORY schema=1 phase=encode query=0 kernel_free=[0-9]+ reserve=8388608 additional=2097152 admitted=1').Count -eq 2
    capture_with_fresh_tile = $tty -match 'SAVE_PREVIEW_CAPTURE schema=1 source=1280x720 output=518x266 left_eye=0 completed=1 existing_readback=0'
    no_preview_rejection = $tty -notmatch 'SAVE_PREVIEW_MEMORY [^\r\n]*admitted=0|SAVE_PREVIEW_IMAGE [^\r\n]*captured=0|SAVE_PREVIEW_ENCODE [^\r\n]*omitted_exception|SAVE_SCREENSHOT_POLICY [^\r\n]*skip=1'
'''
    derive('scripts/run-map-retention-rpcs3-wp1397.ps1','scripts/run-save-preview-roundtrip-rpcs3-wp1399.ps1',[
        ('1397','1399'),('1396','1398'),('MAP-RETENTION','SAVE-PREVIEW-ROUNDTRIP'),('map-retention','save-preview-roundtrip'),
        ('prepare_map_retention_selection_wp1399.py','prepare_save_preview_selection_wp1399.py'),
        ('    no_legacy_screenshot_rejection = ',extra_gates+'    no_legacy_screenshot_rejection = ')])
    derive('tools/assess_map_retention_runtime_wp1397.py','tools/assess_save_preview_roundtrip_wp1399.py',[
        ('1397','1399'),('map-retention','save-preview-roundtrip'),
        ('from PIL import Image','from PIL import Image\nfrom check_save_preview_phases_wp1399 import review_previews'),
        ('assert len(frozen)==22',"assert str(ROOT/'tools/check_save_preview_phases_wp1399.py') in frozen"),
        ("    for path in sorted(EVIDENCE.rglob('*')):",
         "    previews=review_previews(lines,saves,identity['save_fixture'])\n"
         "    checks.update(previews['checks'])\n"
         "    for path in sorted(EVIDENCE.rglob('*')):"),
        ("screenshot_admission_required_for_this_map_test=False,checked_files_sha256=checked)",
         "screenshot_admission_required_for_this_map_test=True,per_save_preview_review=previews,checked_files_sha256=checked)")])
    derived=ROOT/'reports/input/wp1399-save-preview-roundtrip-tool-derivation-v1.json'; assert not derived.exists()
    derived.write_bytes((json.dumps(dict(work_package='WP-1399',derivations=derivations),indent=2)+'\n').encode())
    names=[r[k] for r in derivations for k in ('source','output')]+[
        'tools/prepare_save_preview_roundtrip_wp1399.py','tools/check_save_preview_phases_wp1399.py',
        'scripts/run-native-session-rpcs3-wp1390.ps1','scripts/invoke-shared-rpcs3.ps1',
        'scripts/rpcs3-process-guard.ps1','tools/send_pad_command_wp1370.py',
        'tools/prepare_rpcs3_virtual_pad_profile.py','tools/write_ps3_pregame_display_record_wp1209.py',
        'tools/assess_interior_preview_runtime_wp1394.py','tools/assess_save_preview_runtime_wp1393.py',
        'reports/input/wp1399-save-preview-roundtrip-tool-derivation-v1.json',
        'reports/input/wp1398-completion-seal-v1.json','reports/renderer/wp1398-save-preview-lifetime-isolation-v1.json']
    paths={str(ROOT/n) for n in names}|{str(p) for p in (manifest,output/'result.json',
        output/'stage/USRDIR/EBOOT.BIN',save,audit_path,isolated/'boot-isolation.json')}
    frozen=ROOT/'reports/input/wp1399-save-preview-roundtrip-inputs-v1.json'; assert not frozen.exists()
    frozen.write_bytes((json.dumps({p:digest(p) for p in sorted(paths)},indent=2)+'\n').encode())
    print('WP1399_RUNTIME_PREPARED payloads=398 native_changes=0 hardlinked_inputs=398 frozen_inputs='+str(len(paths)))


if __name__=='__main__': main()
