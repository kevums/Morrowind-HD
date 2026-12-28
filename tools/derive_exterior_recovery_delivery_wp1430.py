"""Build a host-validated hardware candidate; do not claim an emulator run."""
import ast
import json
from pathlib import Path
from prepare_exterior_recovery_wp1430 import ROOT,digest

def main():
    rows=[]
    def derive(src,dst,edits=()):
        s=(ROOT/src).read_text()
        for a,b in [('1429','1430'),('epa-heap','exterior-recovery'),('epa_heap','exterior_recovery'),
                    ('v2.60','v2.61'),('02.60','02.61'),('EPA Heap','Exterior Recovery')]: s=s.replace(a,b)
        for a,b in edits:
            assert a in s,(src,a); s=s.replace(a,b)
        if dst.endswith('.py'): ast.parse(s)
        p=ROOT/dst; assert not p.exists(); p.write_bytes(s.encode())
        rows.append(dict(source=src,source_sha256=digest(ROOT/src),target=dst,target_sha256=digest(p)))
    old=(ROOT/'tools/package_epa_heap_wp1429.py').read_text()
    old=old.replace('1429','1430').replace('epa-heap','exterior-recovery').replace('epa_heap','exterior_recovery')
    begin=old.index('    review_path='); end=old.index('    previous=',begin)
    validation='''    host_path=ROOT/'artifacts/diagnostics/wp1430-exterior-recovery-host-v1/result.json'
    host=load(host_path)
    assert host['host_tests_passed'] and host['asan_ubsan'] and host['scene_recovery_contract_passed']
    assert host['source_manifest_sha256']==native['source_manifest_sha256']
    watch(ISO/'EBOOT.BIN',boot['eboot_sha256'])
    watch(ISO/'openmw-wp1430-runtime-linked.elf',boot['linked_sha256'])
    from build_main_stack_wp1428 import parameters
    parameters((ISO/'openmw-wp1430-runtime-linked.elf').read_bytes(),None)
    isolation=load(ROOT/'reports/renderer/wp1430-exterior-recovery-isolation-audit-v1.json')
    assert isolation['passed'] and isolation['eboot_sha256']==boot['eboot_sha256']
'''
    derive('tools/package_epa_heap_wp1429.py','tools/package_exterior_recovery_wp1430.py',[
        ('wp1428-main-stack-hardware-v1','wp1429-epa-heap-hardware-v1'),
        ('a5abb8be87ea6a55bd0c32c186e3e0640e1ce214aeff9e806524ed8f430fb85d','2fd932c35426bd552667480441344473367611d7131453d07f6e223eb7a7b2c2'),
        (old[begin:end],validation),
        ('wp1428-hardware-package.json','wp1429-hardware-package.json'),
        ('WP1430 EPA heap scratch with WP1427 boot parameters; physical confirmation pending',
         'WP1430 bounded exterior transition recovery; hardware confirmation pending'),
        ("native_audit_sha256=digest(audit_path),runtime_review_sha256=digest(review_path),visual_review_sha256=digest(visual_path),",
         "native_audit_sha256=digest(audit_path),host_result_sha256=digest(host_path),runtime_tested=False,"),
        ("delivery_baseline='WP1428'","delivery_baseline='WP1429'"),
        ('stack_fix_candidate=True','exterior_recovery_candidate=True'),
        ('emulator_new_game_name_dialog_verified=True','emulator_new_game_name_dialog_verified=False,baseline_new_game_hardware_accepted=True'),
    ])
    old=(ROOT/'tools/audit_epa_heap_package_wp1429.py').read_text().replace('1429','1430').replace('epa-heap','exterior-recovery').replace('epa_heap','exterior_recovery')
    begin=old.index('    review='); end=old.index("    check(ISO/'EBOOT.BIN'",begin)
    derive('tools/audit_epa_heap_package_wp1429.py','tools/audit_exterior_recovery_package_wp1430.py',[
        (old[begin:end],'''    host=load(ROOT/'artifacts/diagnostics/wp1430-exterior-recovery-host-v1/result.json',identity['host_result_sha256'])
    assert host['host_tests_passed'] and host['scene_recovery_contract_passed']
    assert not identity['runtime_tested'] and not identity['emulator_new_game_name_dialog_verified']
    assert identity['baseline_new_game_hardware_accepted'] and identity['exterior_recovery_candidate']
'''),
        ('wp1428-main-stack.enabled','wp1429-epa-heap.enabled'),
        ('unchanged_wp1428_payloads','unchanged_wp1429_payloads'),
        ('stack_fix_candidate=True','exterior_recovery_candidate=True'),
        ('emulator_new_game_name_dialog_verified=True','runtime_tested=False,emulator_new_game_name_dialog_verified=False'),
    ])
    for src in ('config/param-openmw-wp1429-epa-heap.xml','scripts/package-epa-heap-wp1429.sh'):
        derive(src,src.replace('1429','1430').replace('epa-heap','exterior-recovery'))
    p=ROOT/'reports/input/wp1430-delivery-tool-derivation-v1.json'; assert not p.exists()
    p.write_bytes((json.dumps(dict(work_package='WP-1430',derivations=rows,
        no_emulator_restarted=True,hardware_testing_delegated_to_user=True),indent=2)+'\n').encode())

if __name__=='__main__': main()
