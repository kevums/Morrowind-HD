"""Prepare ordinary New Game validation of the bounded reference cache."""
import ast
import hashlib
import json
import os
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]


def main():
    checked={};derivations=[]
    def watch(p,h=None):
        p=Path(p).resolve(strict=True);raw=p.read_bytes();actual=hashlib.sha256(raw).hexdigest()
        assert h is None or actual==h,str(p);checked[str(p)]=actual;return raw
    def load(p):return json.loads(watch(p))
    seal=load(ROOT/'reports/input/wp1412-completion-v1.json')
    assert seal['all_owned_sessions_closed'] and seal['startup_attribution_verified']
    for p,h in seal['checked_files_sha256'].items():watch(p,h)
    audit_path=ROOT/'reports/renderer/wp1413-startup-ref-cache-native-audit-v1.json';audit=load(audit_path)
    assert audit['verification_passed'] and audit['shared_reference_cache_verified']
    iso=ROOT/'artifacts/diagnostics/wp1413-startup-ref-cache-isolated-nativepack-v1'
    boot=load(iso/'boot-isolation.json')
    assert boot['native_audit_sha256']==checked[str(audit_path)] and boot['native_identity_sha256']==audit['native_identity_sha256']
    eboot=watch(iso/'EBOOT.BIN');eboot_hash=hashlib.sha256(eboot).hexdigest()
    source=ROOT/'artifacts/diagnostics/wp1410-renderer-update-hardware-v1'
    identity=load(source/'result.json');manifest=watch(source/'PAYLOAD-SHA256SUMS',identity['payload_manifest_sha256'])
    out=ROOT/'artifacts/diagnostics/wp1413-startup-ref-cache-fixture-v1';assert not out.exists();out.mkdir(parents=True)
    rows=[];changed=[]
    for line in manifest.decode().splitlines():
        h,relative=line.split('  ./',1);src=source/'stage'/relative;watch(src,h)
        dest=out/'stage'/relative;dest.parent.mkdir(parents=True,exist_ok=True)
        if relative=='USRDIR/EBOOT.BIN':dest.write_bytes(eboot);changed.append(relative)
        else:os.link(src,dest)
        rows.append(hashlib.sha256(dest.read_bytes()).hexdigest()+'  ./'+relative)
    assert len(rows)==398 and changed==['USRDIR/EBOOT.BIN']
    manifest_path=out/'PAYLOAD-SHA256SUMS';manifest_path.write_bytes(('\n'.join(rows)+'\n').encode());watch(manifest_path)
    identity.update(work_package='WP-1413-TEST-FIXTURE',native_identity_sha256=audit['native_identity_sha256'],
        eboot_sha256=eboot_hash,fresh_profile='OPENMWPS3-W1413',payload_manifest_sha256=checked[str(manifest_path)],
        diagnostic_only=True,test_fixture_only=True,hardware_package_created=False,hardware_package_promoted=False,
        baseline_stage=str(source),changed_payloads=changed)
    (out/'result.json').write_bytes((json.dumps(identity,indent=2)+'\n').encode());watch(out/'result.json')
    def derive(source,target,edits):
        text=watch(ROOT/source).decode().replace('\r\n','\n');changes=[]
        for a,b in edits:
            count=text.count(a);assert count,(source,a);text=text.replace(a,b);changes.append(dict(old=a,new=b,count=count))
        p=ROOT/target;assert not p.exists()
        if p.suffix=='.py':ast.parse(text)
        p.write_bytes(text.encode());watch(p)
        derivations.append(dict(source=source,source_sha256=checked[str(ROOT/source)],path=target,sha256=checked[str(p)],changes=changes))
    derive('scripts/run-startup-scripts-rpcs3-wp1412.ps1','scripts/run-startup-ref-cache-rpcs3-wp1413.ps1',[
        ('1412','1413'),('(1372|1374|1375|1402|1413)','(1372|1374|1375|1402|1412|1413)')])
    derive('scripts/wp1412-new-game-pad.py','scripts/wp1413-new-game-pad.py',[('1412','1413')])
    derive('scripts/close-startup-scripts-wp1412.ps1','scripts/close-startup-ref-cache-wp1413.ps1',[('1412','1413')])
    derive('tests/fixtures/wp1412-new-game-loader-sequence.json','tests/fixtures/wp1413-new-game-loader-sequence.json',[])
    derive('tools/prepare_startup_selection_wp1412.py','tools/prepare_startup_selection_wp1413.py',[('1412','1413')])
    derive('tools/review_new_game_loader_wp1412.py','tools/review_new_game_loader_wp1413.py',[
        ('1412','1413'),('0c85f25ecfd48ca470ec33f2604b107a26a3bc63fbefce66fe873716534f30bf',eboot_hash),
        ('scripts/run-startup-scripts-rpcs3-wp1413.ps1','scripts/run-startup-ref-cache-rpcs3-wp1413.ps1')])
    derive('tools/review_startup_scripts_wp1412.py','tools/review_startup_scripts_wp1413.py',[("work_package='WP-1412'","work_package='WP-1413'")])
    for p in ('scripts/run-game-shell-rpcs3-wp1370.ps1','scripts/invoke-shared-rpcs3.ps1','scripts/rpcs3-process-guard.ps1',
        'tools/prepare_rpcs3_virtual_pad_profile.py','tools/assess_new_game_progress_wp1375.py',
        'platform/ps3/world/StartupReferenceCache.hpp','platform/ps3/diagnostics/StartupScriptTrace.hpp',
        'scripts/invoke-startup-ref-cache-wp1413.ps1'):
        watch(ROOT/p)
    watch(__file__)
    report=ROOT/'reports/input/wp1413-runtime-derivation-v1.json';assert not report.exists()
    report.write_bytes((json.dumps(dict(work_package='WP-1413',derivations=derivations,fixture=str(out),eboot_sha256=eboot_hash,
        changed_payloads=changed,hardware_package_created=False),indent=2)+'\n').encode());watch(report)
    frozen=ROOT/'reports/input/wp1413-loader-inputs-v1.json';assert not frozen.exists()
    frozen.write_bytes((json.dumps(checked,indent=2)+'\n').encode())
    print(f'WP1413_RUNTIME_READY inputs={len(checked)} fixture_payloads=398 changed=1 eboot={eboot_hash}')


if __name__=='__main__':main()
