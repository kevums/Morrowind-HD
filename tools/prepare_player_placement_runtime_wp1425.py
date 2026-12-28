"""Stage one ordinary New Game observation of the diagnostic executable."""
import ast
import json
import os
from pathlib import Path
from prepare_player_placement_trace_wp1425 import ROOT,digest

def main():
    checked={}; derived=[]
    def watch(p,h=None):
        p=Path(p); raw=p.read_bytes(); value=digest(p)
        assert h is None or value==h,str(p)
        checked[str(p)]=value; return raw
    def load(p): return json.loads(watch(p))
    base=ROOT/'artifacts/diagnostics/wp1423-save-preview-hardware-v1'
    out=ROOT/'artifacts/diagnostics/wp1425-player-placement-fixture-v1'; assert not out.exists()
    iso=ROOT/'artifacts/diagnostics/wp1425-player-placement-isolated-nativepack-v1'
    audit=load(ROOT/'reports/renderer/wp1425-player-placement-link-audit-v1.json'); boot=load(iso/'boot-isolation.json')
    assert audit['verification_passed'] and audit['native_identity_sha256']==boot['native_identity_sha256']
    identity=load(base/'result.json'); raw=watch(base/'PAYLOAD-SHA256SUMS',identity['payload_manifest_sha256'])
    rows=[]
    for line in raw.decode().splitlines():
        h,relative=line.split('  ./',1); src=base/'stage'/relative; watch(src,h)
        dst=out/'stage'/relative; dst.parent.mkdir(parents=True,exist_ok=True)
        if relative=='USRDIR/EBOOT.BIN': dst.write_bytes(watch(iso/'EBOOT.BIN',boot['eboot_sha256']))
        else: os.link(src,dst)
        rows.append(digest(dst)+'  ./'+relative)
    assert len(rows)==399
    mf=out/'PAYLOAD-SHA256SUMS'; mf.write_text('\n'.join(rows)+'\n'); watch(mf)
    identity.update(work_package='WP-1425-TEST-FIXTURE',eboot_sha256=boot['eboot_sha256'],
        native_identity_sha256=boot['native_identity_sha256'],native_audit_sha256=boot['native_audit_sha256'],
        fresh_profile=boot['fresh_profile'],payload_manifest_sha256=digest(mf),
        diagnostic_only=True,test_fixture_only=True,hardware_package_created=False,hardware_package_promoted=False,
        baseline_stage=str(base),changed_payloads=['USRDIR/EBOOT.BIN'],current_binary_new_game_retested=False,
        exact_closed_wp1422_executable=False,thumbnail_display_verified=False)
    (out/'result.json').write_text(json.dumps(identity,indent=2)+'\n'); watch(out/'result.json')
    def derive(src,dst,edits):
        before=watch(ROOT/src).decode().replace('\r\n','\n'); text=before; changes=[]
        for a,b in edits:
            n=text.count(a); assert n,(src,a)
            text=text.replace(a,b); changes.append(dict(old=a,new=b,count=n))
        target=ROOT/dst; assert not target.exists()
        if target.suffix=='.py': ast.parse(text)
        target.write_bytes(text.encode()); watch(target)
        derived.append(dict(source=src,source_sha256=checked[str(ROOT/src)],target=dst,target_sha256=digest(target),changes=changes))
    derive('scripts/run-startup-scripts-rpcs3-wp1412.ps1','scripts/run-player-placement-rpcs3-wp1425.ps1',[
        ('1412','1425'),('prepare_startup_selection','prepare_player_placement_selection'),
        ('ValidateRange(660,1200)','ValidateRange(240,1200)'),
        ('(1372|1374|1375|1402|1425)','(1372|1374|1375|1402|1412|1413|1425)')])
    derive('scripts/wp1412-new-game-pad.py','scripts/wp1425-new-game-pad.py',[
        ('1412','1425'),("'duration_ms': 2000","'duration_ms': 180"),
        ("'at_seconds': 540","'at_seconds': 360"),("'at_seconds': 600","'at_seconds': 420")])
    derive('tests/fixtures/wp1412-new-game-loader-sequence.json','tests/fixtures/wp1425-new-game-loader-sequence.json',[
        ('2000','180'),('540','360'),('600','420')])
    derive('tools/prepare_save_preview_selection_wp1422.py','tools/prepare_player_placement_selection_wp1425.py',[('1422','1425')])
    derive('scripts/close-startup-scripts-wp1412.ps1','scripts/close-player-placement-wp1425.ps1',[('1412','1425')])
    derive('scripts/invoke-startup-scripts-wp1412.ps1','scripts/invoke-player-placement-wp1425.ps1',[
        ('1412','1425'),('startup-scripts','player-placement'),('bounded ordinary New Game script profiling','bounded New Game player placement observation'),
        ('player-placement-native-audit-v1','player-placement-link-audit-v1'),('-ObservationSeconds 660','-ObservationSeconds 480')])
    for p in ('scripts/run-native-session-rpcs3-wp1390.ps1','scripts/run-game-shell-rpcs3-wp1370.ps1',
        'scripts/invoke-shared-rpcs3.ps1','scripts/rpcs3-process-guard.ps1','tools/prepare_rpcs3_virtual_pad_profile.py'):
        watch(ROOT/p)
    report=ROOT/'reports/input/wp1425-runtime-derivation-v1.json'; assert not report.exists()
    report.write_text(json.dumps(dict(work_package='WP-1425',derivations=derived,eboot_sha256=boot['eboot_sha256'],
        new_game_presses=1,button_hold_ms=180,guest_reads_while_running=False),indent=2)+'\n'); watch(report)
    frozen=ROOT/'reports/input/wp1425-loader-inputs-v1.json'; assert not frozen.exists()
    frozen.write_text(json.dumps(checked,indent=2)+'\n')
    print('WP1425_RUNTIME_PREPARED one_new_game_press=1 fixture_payloads=399')

if __name__=='__main__': main()
