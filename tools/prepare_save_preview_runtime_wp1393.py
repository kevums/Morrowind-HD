"""Freeze an ordinary Load/save/reload observation of the audited WP1392 image."""
import ast
import hashlib
import json
from pathlib import Path
import shutil

ROOT=Path(__file__).resolve().parents[1]
def digest(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def main():
    base=ROOT/'artifacts/diagnostics/wp1385-controller-hardware-v1'
    assert digest(base/'PAYLOAD-SHA256SUMS')=='5300e5b7a7237c64ebf03f858d878209e5bb4dfa90e2976f2f76c206327ba0da'
    original=json.loads((base/'result.json').read_bytes())
    isolated=ROOT/'artifacts/diagnostics/wp1392-save-preview-isolated-nativepack-v1'
    audit_path=ROOT/'reports/renderer/wp1392-save-preview-native-audit-v1.json'
    assert digest(audit_path)=='680991b329c5d1b248e1ea011007972ea7c753d268bdfda5358c579561dcc398'
    audit=json.loads(audit_path.read_bytes()); boot=json.loads((isolated/'boot-isolation.json').read_bytes())
    assert audit['verification_passed'] and boot['native_audit_sha256']==digest(audit_path)
    assert audit['native_identity_sha256']==boot['native_identity_sha256']
    eboot='9da100095f3428ba6acf8fe1283adcf66660132ab37c958c3749af26668bf23d'
    assert digest(isolated/'EBOOT.BIN')==eboot
    save=ROOT/'artifacts/diagnostics/wp1390-full-route-live-0001/stage/USRDIR/userdata/openmw/saves/1/Day_2___17_Last_Seed_2_p_m_.omwsave'
    assert digest(save)=='53be9edf8451e1765dcc0d39a6695bfb0d070cda53247b94e9327abcc32ec10f'
    output=ROOT/'artifacts/diagnostics/wp1393-save-preview-payload-v1'
    assert not output.exists(); payload=[]; changed=[]
    for line in (base/'PAYLOAD-SHA256SUMS').read_text().splitlines():
        expected,name=line.split('  ./',1); relative=Path(name)
        assert not relative.is_absolute() and '..' not in relative.parts
        source=base/'stage'/relative; assert digest(source)==expected
        if name=='USRDIR/EBOOT.BIN': source=isolated/'EBOOT.BIN'
        target=output/'stage'/relative; target.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(source,target); value=digest(target); payload.append((value,name))
        if value!=expected: changed.append(name)
    assert len(payload)==398 and changed==['USRDIR/EBOOT.BIN']
    manifest=output/'PAYLOAD-SHA256SUMS'
    manifest.write_bytes(''.join(f'{value}  ./{name}\n' for value,name in payload).encode())
    result={k:original[k] for k in ('version','stage_files','sfo_sha256','passive_sentinel','config_sha256','config_bytes','settings_sha256')}
    result.update(work_package='WP-1393-SAVE-PREVIEW-RUNTIME',payload_manifest_sha256=digest(manifest),
        eboot_sha256=eboot,native_identity_sha256=audit['native_identity_sha256'],fresh_profile=boot['fresh_profile'],
        changed_payloads=changed,diagnostic_only=True,save_fixture=str(save),save_fixture_sha256=digest(save),
        save_fixture_bytes=save.stat().st_size,runtime_tested=False,hardware_package_promoted=False)
    (output/'result.json').write_bytes((json.dumps(result,indent=2)+'\n').encode())
    rows=[]
    def derive(source,target,changes):
        text=(ROOT/source).read_text(encoding='utf-8'); edits=[]
        for old,new,count in changes:
            actual=text.count(old)
            if count is None: count=actual
            assert count>0 and actual==count,(source,old,actual,count)
            text=text.replace(old,new); edits.append(dict(old=old,new=new,count=count))
        path=ROOT/target; assert not path.exists(); path.write_bytes(text.encode())
        if target.endswith('.py'): ast.parse(text)
        rows.append(dict(source=source,source_sha256=digest(ROOT/source),output=target,output_sha256=digest(path),changes=edits))
    derive('scripts/wp1389-vgamepad-ui.py','scripts/wp1393-vgamepad-ui.py',[('WP1389','WP1393',None)])
    derive('tools/prepare_reload_selection_wp1389_candidate.py','tools/prepare_save_preview_selection_wp1393.py',[
        ('1388','1392',None)])
    source=(ROOT/'scripts/run-save-reload-rpcs3-wp1389-candidate.ps1').read_text()
    begin=source.index('    two_ordinary_save_loads = '); end=source.index('    native_world_observed = ',begin)
    replacement=r'''    native_session_contract = [bool]$base.passed -and $baseExit -eq 0
    two_ordinary_save_loads = [regex]::Matches($tty, 'Reading save file [^\r\n]+\.omwsave').Count -eq 2
    two_save_headers_read = [regex]::Matches($tty, "Loading saved game '[^\r\n]+' for character '1'").Count -eq 2
    ordinary_load_menu = [regex]::Matches($tty, 'MENU_ACTION schema=1 phase=click name=loadgame').Count -ge 2
    ordinary_save_menu = [regex]::Matches($tty, 'MENU_ACTION schema=1 phase=click name=savegame').Count -eq 1
    ordinary_save_completed = [regex]::Matches($tty, "'[^\r\n]+' is saved in [0-9.]+ms").Count -eq 1
    no_new_game_started = $tty -notmatch 'Starting a new game'
    save_fixture_source_preserved = (Hash-File $SaveFixture) -eq $identity.save_fixture_sha256
    save_fixture_copy_preserved = (Hash-File $saveCopy) -eq $identity.save_fixture_sha256
    two_save_files = @(Get-ChildItem -LiteralPath (Split-Path -Parent $saveCopy) -Filter '*.omwsave').Count -eq 2
    bounded_legacy_preview_decoded = $tty -match 'SAVE_PREVIEW_DECODE schema=1 decoded=1 width=259 height=133 '
    screenshot_handled = $tty -match 'SAVE_PREVIEW_IMAGE schema=1 ' -or $tty -match 'SAVE_SCREENSHOT_POLICY schema=1 [^\r\n]*skip=1'
    no_legacy_screenshot_rejection = $tty -notmatch 'LEGACY_GL_REJECT op=glReadPixels'
    no_ui_staging_oom = $tty -notmatch 'UI_STAGING_OOM|StagingAllocationFailed'
    populated_scene_cleanup = $tty -match 'WP1388_SCENE_CLEAR_RECLAIM schema=1 native_sink=1 geometry_residents=[1-9][0-9]* '
    cleanup_final_snapshot = $tty -match 'WP1388_SCENE_CLEAR_MEMORY schema=1 stage=allocator_trimmed query_result=0'
'''
    derive('scripts/run-save-reload-rpcs3-wp1389-candidate.ps1','scripts/run-save-preview-rpcs3-wp1393.ps1',[
        (source[begin:end],replacement,1),
        ('WP1389','WP1393',None),('WP-1389','WP-1393',None),
        ('wp1389-vgamepad-ui.py','wp1393-vgamepad-ui.py',None),
        ('wp1389-reload-result.json','wp1393-save-preview-result.json',1),
        ('Day_2___17_Last_Seed_3_p_m_.omwsave','Day_2___17_Last_Seed_2_p_m_.omwsave',1),
        ('1388','1392',None),
        # The retained scene-cleanup diagnostics keep their source version.
        ('WP1392_SCENE_CLEAR','WP1388_SCENE_CLEAR',None),
        ('prepare_reload_selection_wp1389_candidate.py','prepare_save_preview_selection_wp1393.py',1),
        ('run-game-shell-rpcs3-wp1387.ps1','run-native-session-rpcs3-wp1390.ps1',None),
        ('[ValidateRange(600,7200)][int] $ObservationSeconds = 2700,',
         '[ValidateRange(600,7200)][int] $ObservationSeconds = 7200,',1),
        ("# The inherited shell runner's session gate is separate from these New Game checks.",
         '# The ordinary native session and save-preview reload gates are both required.',1)])
    for row in rows:
        text=(ROOT/row['source']).read_text()
        for c in row['changes']:
            assert text.count(c['old'])==c['count']; text=text.replace(c['old'],c['new'])
        assert text.encode()==(ROOT/row['output']).read_bytes()
    derivation=ROOT/'reports/input/wp1393-save-preview-tool-derivation-v1.json'; assert not derivation.exists()
    derivation.write_bytes((json.dumps(dict(work_package='WP-1393',passed=True,derivations=rows),indent=2)+'\n').encode())
    names=[r['source'] for r in rows]+[r['output'] for r in rows]+[
        'tools/prepare_save_preview_runtime_wp1393.py','scripts/run-native-session-rpcs3-wp1390.ps1',
        'scripts/invoke-shared-rpcs3.ps1','scripts/rpcs3-process-guard.ps1','tools/capture_rpcs3_printwindow_wp1370.py',
        'tools/send_pad_command_wp1370.py','tools/prepare_rpcs3_virtual_pad_profile.py','tools/write_ps3_pregame_display_record_wp1209.py',
        'reports/input/wp1393-save-preview-tool-derivation-v1.json','reports/renderer/wp1392-save-preview-native-audit-v1.json',
        'artifacts/diagnostics/wp1392-save-preview-isolated-nativepack-v1/boot-isolation.json']
    paths={str((ROOT/n).resolve()) for n in names}|{str(manifest),str(output/'result.json'),str(output/'stage/USRDIR/EBOOT.BIN'),str(save)}
    frozen=ROOT/'reports/input/wp1393-save-preview-inputs-v1.json'; assert not frozen.exists()
    frozen.write_bytes((json.dumps({p:digest(p) for p in sorted(paths)},indent=2)+'\n').encode())
    print('WP1393_RUNTIME_PREPARED payloads=398 changed=EBOOT_only save_unchanged=1 frozen_inputs='+str(len(paths)))

if __name__=='__main__': main()
