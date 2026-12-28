"""Stage the audited WP1403 executable for a zero-input saved-world smoke test."""
import ast
import hashlib
import json
import os
from pathlib import Path
import re
import shutil

ROOT=Path(__file__).resolve().parents[1]
def digest(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    base=ROOT/'artifacts/diagnostics/wp1402-cell-load-trace-hardware-v1'
    out=ROOT/'artifacts/diagnostics/wp1404-composition-smoke-payload-v1'
    native=ROOT/'artifacts/diagnostics/wp1403-composition-order-isolated-nativepack-v1'
    assert not out.exists()
    checked={}
    def watch(path,expected=None):
        path=Path(path).resolve(strict=True); h=digest(path)
        assert expected is None or h==expected,str(path)
        checked[str(path)]=h
        return path
    def read(path,expected=None): return json.loads(watch(path,expected).read_bytes())
    seal=read(ROOT/'reports/input/wp1403-native-completion-seal-v1.json',
        'c58fbd2ed337badfea386623fca2942f55000e5e742013cc35e562b302957037')
    assert seal['candidate_sealed'] and seal['native_session_closed'] and seal['linked']
    audit=read(ROOT/'reports/renderer/wp1403-composition-order-native-audit-v1.json',seal['native_audit_sha256'])
    boot=read(native/'boot-isolation.json')
    assert audit['verification_passed'] and boot['native_audit_sha256']==seal['native_audit_sha256']
    assert boot['native_identity_sha256']==seal['native_identity_sha256']
    eboot=watch(native/'EBOOT.BIN',seal['isolated_eboot_sha256'])
    manifest=watch(base/'PAYLOAD-SHA256SUMS','1539426fc763b42631e2b785fd3b0ef7060d3054dd6aa00d5396ab9616eca1d2')
    original=read(base/'result.json')
    old_fixture=ROOT/'artifacts/diagnostics/wp1368-opaque-preview-rpcs3-v2'
    old_manifest=watch(old_fixture/'PAYLOAD-SHA256SUMS','cb8756f1298d391331a761498eb5af45ce73008d53854727f7309508572c6805')
    old_rows=dict((line.split('  ./',1)[1],line.split('  ./',1)[0]) for line in old_manifest.read_text().splitlines())
    save_relative='USRDIR/userdata/openmw/saves/player/Autosave.omwsave'
    save=watch(old_fixture/'stage'/save_relative,old_rows[save_relative])
    rows=manifest.read_text().splitlines(); assert len(rows)==398
    payload=[]; changed=[]
    for line in rows:
        expected,relative=line.split('  ./',1)
        path=Path(relative); assert not path.is_absolute() and '..' not in path.parts
        source=watch(base/'stage'/path,expected)
        dest=out/'stage'/path; dest.parent.mkdir(parents=True,exist_ok=True)
        if relative=='USRDIR/EBOOT.BIN': os.link(eboot,dest); changed.append(relative)
        elif relative=='USRDIR/openmw/openmw.cfg':
            text=source.read_text()
            assert re.search(r'^skip-menu=false$',text,re.M)
            assert not re.search(r'^(load-savegame|script-run|start)=|^new-game=true',text,re.M)
            dest.write_bytes((text.rstrip('\n')+'\nload-savegame=/dev_hdd0/game/OMWP00010/'+save_relative+'\n').encode())
            changed.append(relative)
        else: os.link(source,dest)
        payload.append((relative,digest(dest)))
    dest=out/'stage'/save_relative; dest.parent.mkdir(parents=True,exist_ok=True); os.link(save,dest)
    payload.append((save_relative,digest(dest)))
    for key in ('wp1298-nearby-render-census.enabled','wp1324-later-scene-capture.enabled'):
        old='/dev_hdd0/game/OMWP00010/USRDIR/openmw/'+key
        mapping,=[entry for entry in boot['replacements'] if entry['old']==old]
        prefix='/dev_hdd0/game/OMWP00010/'
        assert mapping['new'].startswith(prefix) and mapping['new'].endswith('.w1403of')
        relative=mapping['new'][len(prefix):]
        dest=out/'stage'/relative
        dest.write_bytes(b'WP1404 automatic saved-world framebuffer capture; no input automation\n')
        payload.append((relative,digest(dest)))
    assert len(payload)==401
    result_manifest=out/'PAYLOAD-SHA256SUMS'
    result_manifest.write_bytes(''.join(h+'  ./'+p+'\n' for p,h in sorted(payload)).encode())
    original.update(work_package='WP-1404-COMPOSITION-SMOKE',stage_files=401,
        eboot_sha256=digest(eboot),native_identity_sha256=seal['native_identity_sha256'],
        native_audit_sha256=seal['native_audit_sha256'],fresh_profile='OPENMWPS3-W1403',
        payload_manifest_sha256=digest(result_manifest),changed_payloads=changed,
        save_fixture=str(save),save_fixture_sha256=digest(save),
        immutable_payloads_hardlinked=True,runtime_tested=False,hardware_package_promoted=False)
    (out/'result.json').write_bytes((json.dumps(original,indent=2)+'\n').encode())

    derivations=[]
    def derive(src,dst,edits):
        source=watch(ROOT/src); text=source.read_text(); changes=[]
        for old,new in edits:
            count=text.count(old); assert count,(src,old)
            text=text.replace(old,new); changes.append(dict(old=old,new=new,count=count))
        destination=ROOT/dst; assert not destination.exists()
        destination.write_bytes(text.encode())
        if destination.suffix=='.py': ast.parse(text)
        watch(destination)
        derivations.append(dict(source=src,source_sha256=digest(source),output=dst,
            output_sha256=digest(destination),changes=changes))
    derive('tools/prepare_boot_selection_wp1380.py','tools/prepare_composition_selection_wp1404.py',[
        ('1379','1403')])
    runner=(ROOT/'scripts/run-main-scene-profiles-v2-rpcs3-wp1380.ps1').read_text()
    remove_capture=runner[runner.index('# Renderer capture is independent;'):runner.index('$config = Get-Content')]
    capture_start=runner[runner.index("$captureNames = @('openmw_ps3_wp1182"):runner.index('foreach ($ordinal in 1..3)')]
    helper_start=runner[runner.index('    $helperArguments = @('):runner.index('    $helper = Start-Process')]
    derive('scripts/run-main-scene-profiles-v2-rpcs3-wp1380.ps1','scripts/run-composition-smoke-rpcs3-wp1404.ps1',[
        (remove_capture,''),
        (capture_start,"$captureNames = @('openmw_ps3_wp1298_nearby_readback.txt','openmw_ps3_wp1298_nearby_frame.ppm')\n"),
        (helper_start,"    $helperArguments = @(('\"{0}\"' -f (Join-Path $PSScriptRoot 'wp1404-neutral-pad.py')), '--stop-file', ('\"{0}\"' -f $helperStop), '--profile-input', ('\"{0}\"' -f $templatePath), '--profile-output', ('\"{0}\"' -f $virtualProfile), '--command-directory', ('\"{0}\"' -f $commands), '--hold-seconds', ($ObservationSeconds + 120))\n"),
        ('# WP1380 v2: profile-specific logical-window settings audit; unchanged WP1379 EBOOT.',
         '# WP1404: timed saved-world rendering; no controller or UI commands.'),
        ('1379','1403'),('wp1373-vgamepad-ui.py','wp1404-neutral-pad.py'),
        ('WP1373_VGAMEPAD_READY','WP1404_NEUTRAL_PAD_READY'),
        ('tools/prepare_boot_selection_wp1380.py','tools/prepare_composition_selection_wp1404.py'),
        ('(1372|1374|1375|1403)','(1372|1374|1375|1402|1403)'),
        ('    Copy-Item -LiteralPath $source -Destination $destination\n',
         "    if ($relative.StartsWith('USRDIR/config/') -or $relative.StartsWith('USRDIR/userdata/') -or $relative.EndsWith('.cfg')) {\n"
         "        Copy-Item -LiteralPath $source -Destination $destination\n"
         "    } else { [void](New-Item -ItemType HardLink -Path $destination -Target $source) }\n"),
        ("    preview_published = $tty -match 'OPENMW_PS3_PREVIEW_CAPTURE schema=1 [^\\r\\n]*published=1'\n",''),
        ("    controller_helper_completed = [IO.File]::ReadAllText($helperOut) -match 'WP1373_VGAMEPAD_DONE bootstrap=0 commands=[1-9][0-9]* captured=1'",
         "    controller_helper_completed = [IO.File]::ReadAllText($helperOut) -match 'WP1404_NEUTRAL_PAD_DONE commands=0 guest_reads=0'\n"
         "    no_controller_commands = @(Get-ChildItem -LiteralPath $commands -Force).Count -eq 0"),
        ("    capture_key_preserved = (Hash-File $captureKey) -eq $captureKeyHash\n",''),
        ("-Filter '*.w1403of').Count -eq 3", "-Filter '*.w1403of').Count -eq 2"),
        ("    capture_ready_emitted = [IO.File]::ReadAllText($helperOut) -match 'WP1373_COMMAND_DONE .*\"kind\": \"capture\"'\n",''),
        ("    capture_collected = (Test-Path -LiteralPath (Join-Path $EvidenceDirectory $captureNames[1])) -and (Test-Path -LiteralPath (Join-Path $EvidenceDirectory $captureNames[2]))",
         "    capture_collected = @( $captureNames | Where-Object { -not (Test-Path -LiteralPath (Join-Path $EvidenceDirectory $_)) } ).Count -eq 0"),
        ('WP-1380-MAIN-SCENE-PROFILES','WP-1404-COMPOSITION-SMOKE'),
        ('wp1380-main-scene-profiles-v2-result.json','wp1404-composition-smoke-result.json'),
        ('interactive_commands=$true','interactive_commands=$false'),
    ])
    for relative in ('scripts/wp1404-neutral-pad.py','scripts/run-game-shell-rpcs3-wp1370.ps1',
        'scripts/invoke-shared-rpcs3.ps1','scripts/rpcs3-process-guard.ps1',
        'tools/prepare_rpcs3_virtual_pad_profile.py','tools/write_ps3_pregame_display_record_wp1209.py'):
        watch(ROOT/relative)
    watch(__file__); watch(result_manifest); watch(out/'result.json')
    derived=ROOT/'reports/input/wp1404-runtime-tool-derivation-v1.json'; assert not derived.exists()
    derived.write_bytes((json.dumps(dict(work_package='WP-1404',derivations=derivations),indent=2)+'\n').encode())
    watch(derived)
    frozen=ROOT/'reports/input/wp1404-composition-runtime-inputs-v1.json'; assert not frozen.exists()
    frozen.write_bytes((json.dumps(checked,indent=2)+'\n').encode())
    print('WP1404_COMPOSITION_RUNTIME_PREPARED payloads=401 command_count=0')


if __name__=='__main__': main()
