"""Prepare update packaging with a mandatory closed transition-test gate."""
import json
from pathlib import Path
import hashlib

ROOT=Path(__file__).resolve().parents[1]
def main():
    pairs=[
        ('tools/package_exterior_recovery_wp1430.py','tools/package_exterior_heap_wp1432.py'),
        ('tools/audit_exterior_recovery_package_wp1430.py','tools/audit_exterior_heap_package_wp1432.py'),
        ('scripts/package-exterior-recovery-wp1430.sh','scripts/package-exterior-heap-wp1432.sh'),
        ('config/param-openmw-wp1430-exterior-recovery.xml','config/param-openmw-wp1432-exterior-heap.xml'),
    ]
    rows=[]
    for a,b in pairs:
        src,dst=ROOT/a,ROOT/b; assert not dst.exists()
        s=src.read_text().replace('1430','1432').replace('2.61','2.62')
        s=s.replace('exterior-recovery','exterior-heap').replace('exterior_recovery','exterior_heap')
        s=s.replace('Exterior Recovery','Exterior Streaming')
        s=s.replace('wp1429-epa-heap-hardware-v1','wp1430-exterior-recovery-hardware-v1')
        s=s.replace('wp1429-hardware-package.json','wp1430-hardware-package.json')
        s=s.replace('USRDIR/openmw/wp1429-epa-heap.enabled','USRDIR/openmw/wp1430-exterior-recovery.enabled')
        s=s.replace('WP1429','WP1430').replace('unchanged_wp1429_payloads','unchanged_wp1430_payloads')
        s=s.replace('2fd932c35426bd552667480441344473367611d7131453d07f6e223eb7a7b2c2',
            'e5719ac92f6a129addf39b2500fde3a124b1cb32c41897eead12ca55f48f1e39')
        s=s.replace('runtime_tested=False','runtime_tested=True')
        s=s.replace("assert not identity['runtime_tested'] and not identity['emulator_new_game_name_dialog_verified']",
            "assert identity['runtime_tested'] and not identity['emulator_new_game_name_dialog_verified']")
        if a.startswith('tools/package_'):
            s=s.replace('"""Package the closed placement diagnostic over the existing OMWP00010 installation."""',
                '"""Package verified exterior streaming changes over the existing OMWP00010 installation."""')
            s=s.replace("    previous=load(ROOT/'reports/input/wp1430-hardware-package.json')", """    runtime_path=ROOT/'reports/renderer/wp1432-exterior-runtime-assessment-v1.json'
    runtime=load(runtime_path)
    assert runtime['passed'] and runtime['eboot_sha256']==boot['eboot_sha256']
    assert runtime['repeated_actual_door_exits'] >= 2 and runtime['movement_reactivation_verified']
    assert runtime['post_run_restoration_verified'] and not runtime['physical_ps3_evidence']
    for p,h in runtime['checked_files_sha256'].items(): watch(p,h)
    previous=load(ROOT/'reports/input/wp1430-hardware-package.json')""")
            s=s.replace("trace_result_sha256=digest(trace_path),runtime_tested=True,",
                "trace_result_sha256=digest(trace_path),runtime_tested=True,runtime_assessment_sha256=digest(runtime_path),")
            s=s.replace('WP1432 bounded exterior transition recovery; hardware confirmation pending',
                'WP1432 segmented heap reserve for persistent exterior streaming; hardware confirmation pending')
        elif a.startswith('tools/audit_'):
            s=s.replace("    assert identity['baseline_new_game_hardware_accepted']", """    runtime=load(ROOT/'reports/renderer/wp1432-exterior-runtime-assessment-v1.json',identity['runtime_assessment_sha256'])
    assert runtime['passed'] and runtime['eboot_sha256']==identity['eboot_sha256']
    assert runtime['repeated_actual_door_exits'] >= 2 and runtime['movement_reactivation_verified']
    assert identity['baseline_new_game_hardware_accepted']""")
        dst.write_bytes(s.encode())
        rows.append(dict(source=a, source_sha256=hashlib.sha256(src.read_bytes()).hexdigest(),
            target=b,target_sha256=hashlib.sha256(dst.read_bytes()).hexdigest()))
    out=ROOT/'reports/input/wp1432-package-tool-derivation-v1.json'; assert not out.exists()
    out.write_bytes((json.dumps(rows,indent=2)+'\n').encode())
    print('WP1432_PACKAGE_TOOLS_READY runtime_acceptance_required=1')

if __name__=='__main__': main()
