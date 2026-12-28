"""Stage one diagnostic executable and derive the ordinary New Game observation."""
import ast
import hashlib
import json
import os
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]


def main():
    checked={}; derivations=[]
    def watch(p,expected=None):
        p=Path(p).resolve(strict=True); raw=p.read_bytes(); h=hashlib.sha256(raw).hexdigest()
        assert expected is None or h==expected,str(p)
        checked[str(p)]=h; return raw
    def load(p): return json.loads(watch(p))
    prior=load(ROOT/'reports/input/wp1411-completion-v1.json')
    for p,h in prior['checked_files_sha256'].items(): watch(p,h)
    audit_path=ROOT/'reports/renderer/wp1412-startup-scripts-native-audit-v1.json'; audit=load(audit_path)
    assert audit['verification_passed'] and audit['work_package']=='WP-1412'
    isolated=ROOT/'artifacts/diagnostics/wp1412-startup-scripts-isolated-nativepack-v1'
    boot=load(isolated/'boot-isolation.json')
    assert boot['native_audit_sha256']==checked[str(audit_path)] and boot['native_identity_sha256']==audit['native_identity_sha256']
    eboot=watch(isolated/'EBOOT.BIN'); eboot_hash=hashlib.sha256(eboot).hexdigest()
    source=ROOT/'artifacts/diagnostics/wp1410-renderer-update-hardware-v1'
    out=ROOT/'artifacts/diagnostics/wp1412-startup-scripts-fixture-v1'; assert not out.exists()
    identity=load(source/'result.json'); manifest=watch(source/'PAYLOAD-SHA256SUMS',identity['payload_manifest_sha256'])
    out.mkdir(parents=True)
    rows=[]; changed=[]
    for line in manifest.decode().splitlines():
        h,relative=line.split('  ./',1); src=source/'stage'/relative
        raw=watch(src,h); dest=out/'stage'/relative; dest.parent.mkdir(parents=True,exist_ok=True)
        if relative=='USRDIR/EBOOT.BIN': dest.write_bytes(eboot); changed.append(relative)
        else: os.link(src,dest)
        rows.append(hashlib.sha256(dest.read_bytes()).hexdigest()+'  ./'+relative)
    assert len(rows)==398 and changed==['USRDIR/EBOOT.BIN']
    m=out/'PAYLOAD-SHA256SUMS'; m.write_bytes(('\n'.join(rows)+'\n').encode()); watch(m)
    identity.update(work_package='WP-1412-TEST-FIXTURE',native_identity_sha256=audit['native_identity_sha256'],
        eboot_sha256=eboot_hash,fresh_profile='OPENMWPS3-W1412',payload_manifest_sha256=checked[str(m)],
        diagnostic_only=True,test_fixture_only=True,hardware_package_created=False,hardware_package_promoted=False,
        baseline_stage=str(source),changed_payloads=changed)
    (out/'result.json').write_bytes((json.dumps(identity,indent=2)+'\n').encode()); watch(out/'result.json')
    def derive(source,target,edits):
        text=watch(ROOT/source).decode().replace('\r\n','\n'); changes=[]
        for a,b in edits:
            count=text.count(a); assert count,(source,a)
            text=text.replace(a,b); changes.append(dict(old=a,new=b,count=count))
        p=ROOT/target; assert not p.exists()
        if p.suffix=='.py': ast.parse(text)
        p.write_bytes(text.encode()); watch(p)
        derivations.append(dict(source=source,source_sha256=checked[str(ROOT/source)],path=target,sha256=checked[str(p)],changes=changes))
    derive('scripts/run-new-game-loader-rpcs3-wp1411.ps1','scripts/run-startup-scripts-rpcs3-wp1412.ps1',[
        ('1411','1412'),('1408','1412'),('prepare_uniform_candidate_selection','prepare_startup_selection')])
    derive('scripts/wp1411-new-game-pad.py','scripts/wp1412-new-game-pad.py',[('1411','1412')])
    derive('scripts/close-new-game-loader-wp1411.ps1','scripts/close-startup-scripts-wp1412.ps1',[('1411','1412')])
    derive('tests/fixtures/wp1411-new-game-loader-sequence.json','tests/fixtures/wp1412-new-game-loader-sequence.json',[])
    derive('tools/prepare_uniform_candidate_selection_wp1408.py','tools/prepare_startup_selection_wp1412.py',[('1408','1412')])
    derive('tools/review_new_game_loader_wp1411.py','tools/review_new_game_loader_wp1412.py',[
        ('1411','1412'),('1408','1412'),
        ('06057e3da9788f30a7751c6acb5eff7e39fe9b43e5882c11919833d6234fc0ee',eboot_hash),
        ('scripts/run-new-game-loader-rpcs3-wp1412.ps1','scripts/run-startup-scripts-rpcs3-wp1412.ps1')])
    for p in ('scripts/run-game-shell-rpcs3-wp1370.ps1','scripts/invoke-shared-rpcs3.ps1',
        'scripts/rpcs3-process-guard.ps1','tools/prepare_rpcs3_virtual_pad_profile.py',
        'tools/assess_new_game_progress_wp1375.py','platform/ps3/world/CellLoadTrace.hpp',
        'platform/ps3/diagnostics/StartupScriptTrace.hpp','scripts/invoke-startup-scripts-wp1412.ps1'):
        watch(ROOT/p)
    watch(__file__)
    report=ROOT/'reports/input/wp1412-runtime-derivation-v1.json'; assert not report.exists()
    report.write_bytes((json.dumps(dict(work_package='WP-1412',derivations=derivations,fixture=str(out),
        eboot_sha256=eboot_hash,changed_payloads=changed,hardware_package_created=False),indent=2)+'\n').encode()); watch(report)
    frozen=ROOT/'reports/input/wp1412-loader-inputs-v1.json'; assert not frozen.exists()
    frozen.write_bytes((json.dumps(checked,indent=2)+'\n').encode())
    print(f'WP1412_RUNTIME_READY inputs={len(checked)} fixture_payloads=398 changed=1 eboot={eboot_hash}')


if __name__=='__main__': main()
