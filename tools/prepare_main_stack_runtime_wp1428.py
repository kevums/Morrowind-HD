"""Derive bounded ordinary-New-Game observations for the two stack sizes."""
import ast
import json
import os
from pathlib import Path
from build_main_stack_wp1428 import ROOT,digest

def main():
    checked={}; derivations=[]
    def watch(p,h=None):
        p=Path(p); data=p.read_bytes(); v=digest(p); assert h is None or h==v,str(p)
        checked[str(p)]=v; return data
    def load(p): return json.loads(watch(p))
    base=ROOT/'artifacts/diagnostics/wp1427-bullet-sweep-hardware-v1'
    old=load(base/'result.json'); rows=watch(base/'PAYLOAD-SHA256SUMS',old['payload_manifest_sha256']).decode().splitlines()
    for role in ('candidate','control'):
        label='wp1428-main-stack-'+('64k-control-' if role=='control' else '')
        iso=ROOT/('artifacts/diagnostics/'+label+'isolated-nativepack-v2')
        fixture=ROOT/('artifacts/diagnostics/'+label+'fixture-v1'); assert not fixture.exists()
        boot=load(iso/'boot-isolation.json')
        audit=load(ROOT/('reports/renderer/'+('wp1428-main-stack-64k-control-audit-v2.json' if role=='control' else 'wp1428-main-stack-link-audit-v2.json')))
        assert audit['verification_passed'] and audit['native_identity_sha256']==boot['native_identity_sha256']
        manifest=[]
        for line in rows:
            h,n=line.split('  ./',1); src=base/'stage'/n; watch(src,h)
            dst=fixture/'stage'/n; dst.parent.mkdir(parents=True,exist_ok=True)
            if n=='USRDIR/EBOOT.BIN': dst.write_bytes(watch(iso/'EBOOT.BIN',boot['eboot_sha256']))
            else: os.link(src,dst)
            manifest.append(digest(dst)+'  ./'+n)
        mf=fixture/'PAYLOAD-SHA256SUMS'; mf.write_text('\n'.join(manifest)+'\n'); watch(mf)
        identity=dict(old,work_package='WP-1428-TEST-FIXTURE',role=role,eboot_sha256=boot['eboot_sha256'],
            native_identity_sha256=boot['native_identity_sha256'],native_audit_sha256=boot['native_audit_sha256'],
            fresh_profile=boot['fresh_profile'],payload_manifest_sha256=digest(mf),test_fixture_only=True,
            changed_payloads=['USRDIR/EBOOT.BIN'],explicit_main_stack_bytes=boot['explicit_main_stack_bytes'])
        (fixture/'result.json').write_text(json.dumps(identity,indent=2)+'\n'); watch(fixture/'result.json')
    def derive(src,dst,edits=()):
        original=watch(ROOT/src).decode().replace('\r\n','\n'); s=original.replace('1427','1428').replace('bullet-sweep','main-stack').replace('bullet_sweep','main_stack')
        s=s.replace('w1428_main_stack.txt','w1428_bullet_sweep.txt')
        for a,b in edits:
            assert a in s,(src,a); s=s.replace(a,b)
        s=s.replace('isolated-nativepack-v1','isolated-nativepack-v2').replace('link-audit-v1','link-audit-v2').replace('64k-control-audit-v1','64k-control-audit-v2')
        p=ROOT/dst; assert not p.exists()
        if p.suffix=='.py': ast.parse(s)
        p.write_bytes(s.encode()); watch(p)
        derivations.append(dict(source=src,source_sha256=digest(ROOT/src),target=dst,target_sha256=digest(p)))
    derive('scripts/run-bullet-sweep-rpcs3-wp1427.ps1','scripts/run-main-stack-rpcs3-wp1428.ps1')
    derive('scripts/wp1427-new-game-pad.py','scripts/wp1428-new-game-pad.py')
    derive('tests/fixtures/wp1427-new-game-loader-sequence.json','tests/fixtures/wp1428-new-game-loader-sequence.json')
    derive('tools/prepare_bullet_sweep_selection_wp1427.py','tools/prepare_main_stack_selection_wp1428.py')
    derive('scripts/close-bullet-sweep-wp1427.ps1','scripts/close-main-stack-wp1428.ps1')
    derive('scripts/invoke-bullet-sweep-wp1427.ps1','scripts/invoke-main-stack-wp1428.ps1')
    # The same schedule, executable code and content are used for the 64 KiB negative control.
    derive('scripts/invoke-bullet-sweep-wp1427.ps1','scripts/invoke-main-stack-control-wp1428.ps1',[
        ('wp1428-loader-mono-session-v1.out','wp1428-loader-control-session-v1.out'),
        ('wp1428-main-stack-fixture-v1','wp1428-main-stack-64k-control-fixture-v1'),
        ('wp1428-main-stack-isolated-nativepack-v1','wp1428-main-stack-64k-control-isolated-nativepack-v1'),
        ('wp1428-main-stack-link-audit-v1','wp1428-main-stack-64k-control-audit-v1'),
        ('wp1428-main-stack-mono-0001','wp1428-main-stack-control-0001')])
    derive('tools/review_bullet_sweep_runtime_wp1427.py','tools/review_main_stack_runtime_wp1428.py',[
        ("    phases={r['phase'] for r in bullet}","    assert bullet[1]['script']=='a_1032144_b_1048576'\n    phases={r['phase'] for r in bullet}")])
    for n in ('scripts/run-native-session-rpcs3-wp1390.ps1','scripts/run-game-shell-rpcs3-wp1370.ps1',
              'scripts/invoke-shared-rpcs3.ps1','scripts/rpcs3-process-guard.ps1','tools/prepare_rpcs3_virtual_pad_profile.py'):
        watch(ROOT/n)
    p=ROOT/'reports/input/wp1428-runtime-derivation-v1.json'; assert not p.exists()
    p.write_text(json.dumps(dict(work_package='WP-1428',derivations=derivations,guest_reads_while_running=False,
        tested_stack_bytes=[65536,1048576],only_elf_difference='one byte of main stack size'),indent=2)+'\n'); watch(p)
    p=ROOT/'reports/input/wp1428-loader-inputs-v1.json'; assert not p.exists()
    p.write_text(json.dumps(checked,indent=2)+'\n')
    print('WP1428_RUNTIME_READY roles=control,candidate one_new_game_press_each=1')

if __name__=='__main__': main()
