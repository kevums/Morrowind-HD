"""Reuse package inventory and signing checks with the tested heap-scratch executable."""
import ast
import json
from pathlib import Path
from prepare_epa_heap_wp1429 import ROOT,digest
def main():
    rows=[]
    def derive(src,dst,edits=()):
        s=(ROOT/src).read_text()
        for a,b in [('1428','1429'),('main-stack','epa-heap'),('main_stack','epa_heap'),
                    ('v2.59','v2.60'),('02.59','02.60'),('isolated-nativepack-v2','isolated-nativepack-v1'),
                    ('nativepack-v3','nativepack-v1'),('link-audit-v2','link-audit-v1')]: s=s.replace(a,b)
        for a,b in edits:
            assert a in s,(src,a); s=s.replace(a,b)
        if dst.endswith('.py'): ast.parse(s)
        p=ROOT/dst; assert not p.exists(); p.write_bytes(s.encode())
        rows.append(dict(source=src,source_sha256=digest(ROOT/src),target=dst,target_sha256=digest(p)))
    derive('tools/package_main_stack_wp1428.py','tools/package_epa_heap_wp1429.py',[
        ('wp1427-bullet-sweep-hardware-v1','wp1428-main-stack-hardware-v1'),
        ('32bb4aaad45642ed2375f9de04577e2dc289dae03ef8faa61c3f02d3bd2c769d','a5abb8be87ea6a55bd0c32c186e3e0640e1ce214aeff9e806524ed8f430fb85d'),
        ('==(0,60)','==(1,59)'),
        ("    assert boot['explicit_epa_heap_bytes']==1048576\n    comparison=load(ROOT/'reports/input/wp1429-stack-comparison-v1.json')\n    assert comparison['candidate_passed'] and comparison['both_sessions_closed']",
         "    from build_main_stack_wp1428 import parameters\n    parameters((ISO/'openmw-wp1429-runtime-linked.elf').read_bytes(),None)\n    stress=load(ROOT/'reports/input/wp1429-loader-64k-review-v1.json')\n    assert stress['scoped_passed'] and stress['all_owned_sessions_closed']"),
        ('wp1427-hardware-package.json','wp1428-hardware-package.json'),
        ('WP1429 explicit 1 MiB main stack; physical confirmation pending','WP1429 EPA heap scratch with WP1427 boot parameters; physical confirmation pending'),
        ('OpenMW PS3 WP1429 Main Stack','OpenMW PS3 WP1429 EPA Heap'),
        ('rebuilt_game_objects=0,retained_game_objects=60,added_process_parameter_objects=1','rebuilt_game_objects=1,retained_game_objects=59,added_process_parameter_objects=0'),
        ("delivery_baseline='WP1427'","delivery_baseline='WP1428'"),
        ('explicit_epa_heap_bytes=1048576','process_parameters_unchanged_from_wp1427=True,epa_heap_scratch=True'),
        ('retained=396 stack_bytes=1048576','retained=396 epa_heap_scratch=1')])
    derive('tools/audit_main_stack_package_wp1428.py','tools/audit_epa_heap_package_wp1429.py',[
        ("identity['explicit_epa_heap_bytes']==1048576","identity['process_parameters_unchanged_from_wp1427'] and identity['epa_heap_scratch']"),
        ('wp1427-bullet-sweep.enabled','wp1428-main-stack.enabled'),
        ('unchanged_wp1427_payloads','unchanged_wp1428_payloads'),
        ('OpenMW PS3 WP1429 Main Stack','OpenMW PS3 WP1429 EPA Heap'),
        ('explicit_epa_heap_bytes=1048576','process_parameters_unchanged_from_wp1427=True,epa_heap_scratch=True')])
    for src in ('config/param-openmw-wp1428-main-stack.xml','scripts/package-main-stack-wp1428.sh','scripts/close-main-stack-package-wp1428.ps1'):
        derive(src,src.replace('1428','1429').replace('main-stack','epa-heap'),[
            ('OpenMW PS3 WP1429 Main Stack','OpenMW PS3 WP1429 EPA Heap')] if src.endswith('.xml') else [])
    p=ROOT/'reports/input/wp1429-delivery-tool-derivation-v1.json'; assert not p.exists()
    p.write_bytes((json.dumps(dict(work_package='WP-1429',derivations=rows),indent=2)+'\n').encode())
if __name__=='__main__': main()
