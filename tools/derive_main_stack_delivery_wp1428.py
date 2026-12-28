"""Reuse the audited update packaging with WP1428 identities and stack checks."""
import ast
import json
from pathlib import Path
from build_main_stack_wp1428 import ROOT,digest

def main():
    rows=[]
    def derive(src,dst,edits=()):
        p=ROOT/src; original=p.read_bytes(); s=original.decode()
        for a,b in [('1427','1428'),('bullet-sweep','main-stack'),('bullet_sweep','main_stack'),
                    ('v2.58','v2.59'),('02.58','02.59')]+list(edits):
            s=s.replace(a,b)
        s=s.replace('isolated-nativepack-v1','isolated-nativepack-v2').replace('link-audit-v1','link-audit-v2')
        if dst.endswith('.py'): ast.parse(s)
        out=ROOT/dst
        if out.exists(): assert out.read_bytes()==s.encode(),dst
        else: out.write_bytes(s.encode())
        rows.append(dict(source=src,source_sha256=digest(p),target=dst,target_sha256=digest(out)))
    derive('tools/package_bullet_sweep_wp1427.py','tools/package_main_stack_wp1428.py',[
        ('wp1426-ground-query-hardware-v1','wp1427-bullet-sweep-hardware-v1'),
        ('wp1428-main-stack-nativepack-v1','wp1428-main-stack-nativepack-v3'),
        ('5eb112c29cdde38ed06f815f16ac89d6cbd94b739a6c791f915b3dbb488361a5','32bb4aaad45642ed2375f9de04577e2dc289dae03ef8faa61c3f02d3bd2c769d'),
        ('==(7,53)','==(0,60)'),
        ('controlled_game_objects=60,rebuilt_game_objects=7,retained_game_objects=53','controlled_game_objects=60,rebuilt_game_objects=0,retained_game_objects=60,added_process_parameter_objects=1'),
        ('wp1426-hardware-package.json','wp1427-hardware-package.json'),
        ("delivery_baseline='WP1426'","delivery_baseline='WP1427'"),
        ('diagnostic_only=True','diagnostic_only=False,explicit_main_stack_bytes=1048576,stack_fix_candidate=True'),
        ('WP1428 New Game Bullet sweep diagnostic; hardware fix not yet established','WP1428 explicit 1 MiB main stack; physical confirmation pending'),
        ('OpenMW PS3 WP1428 New Game Trace','OpenMW PS3 WP1428 Main Stack'),
        ('retained=396 diagnostic=1','retained=396 stack_bytes=1048576'),
        ("    previous=load(ROOT/'reports/input/wp1427-hardware-package.json')", "    assert boot['explicit_main_stack_bytes']==1048576\n    comparison=load(ROOT/'reports/input/wp1428-stack-comparison-v1.json')\n    assert comparison['candidate_passed'] and comparison['both_sessions_closed']\n    previous=load(ROOT/'reports/input/wp1427-hardware-package.json')")])
    derive('tools/audit_bullet_sweep_package_wp1427.py','tools/audit_main_stack_package_wp1428.py',[
        ("assert identity['diagnostic_only']", "assert identity['explicit_main_stack_bytes']==1048576 and not identity['diagnostic_only']"),
        ('wp1426-ground-query.enabled','wp1427-bullet-sweep.enabled'),
        ('unchanged_wp1426_payloads','unchanged_wp1427_payloads'),
        ('OpenMW PS3 WP1428 New Game Trace','OpenMW PS3 WP1428 Main Stack'),
        ('diagnostic_only=True','diagnostic_only=False,explicit_main_stack_bytes=1048576,stack_fix_candidate=True')])
    for src,dst in [('config/param-openmw-wp1427-bullet-sweep.xml','config/param-openmw-wp1428-main-stack.xml'),
                    ('scripts/package-bullet-sweep-wp1427.sh','scripts/package-main-stack-wp1428.sh'),
                    ('scripts/close-bullet-sweep-package-wp1427.ps1','scripts/close-main-stack-package-wp1428.ps1')]:
        derive(src,dst,[('OpenMW PS3 WP1428 New Game Trace','OpenMW PS3 WP1428 Main Stack')])
    out=ROOT/'reports/input/wp1428-delivery-tool-derivation-v3.json'; assert not out.exists()
    out.write_text(json.dumps(dict(work_package='WP-1428',derivations=rows),indent=2)+'\n')

if __name__=='__main__': main()
