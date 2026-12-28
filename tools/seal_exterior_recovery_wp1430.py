"""Seal the hardware candidate without implying an unperformed runtime test."""
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
def digest(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def main():
    checked={}
    def read(p):
        p=Path(p); checked[str(p)]=digest(p); return json.loads(p.read_bytes())
    package=read(ROOT/'reports/input/wp1430-hardware-package.json')
    assert package['raw_package_verified'] and package['finalized_header_verified']
    assert not package['runtime_tested'] and not package['physical_ps3_tested']
    native=read(ROOT/'artifacts/diagnostics/wp1430-exterior-recovery-nativepack-v1/candidate-identity.json')
    assert native['control_reproduced_exactly'] and native['source_restored'] and native['inputs_unchanged']
    assert (native['rebuilt_game_objects'],native['retained_game_objects'])==(1,59)
    audit=read(ROOT/'reports/renderer/wp1430-exterior-recovery-link-audit-v1.json')
    isolation=read(ROOT/'reports/renderer/wp1430-exterior-recovery-isolation-audit-v1.json')
    boot=read(ROOT/'artifacts/diagnostics/wp1430-exterior-recovery-isolated-nativepack-v1/boot-isolation.json')
    assert audit['verification_passed'] and isolation['passed']
    assert boot['eboot_sha256']==package['eboot_sha256']==isolation['eboot_sha256']
    assert boot['native_identity_sha256']==audit['native_identity_sha256']
    host=read(ROOT/'artifacts/diagnostics/wp1430-exterior-recovery-host-v1/result.json')
    trace=read(ROOT/'artifacts/diagnostics/wp1430-exterior-trace-host-v1/result.json')
    assert host['host_tests_passed'] and trace['passed'] and host['asan_ubsan'] and trace['asan_ubsan']
    # Deduplicate the current build's recorded inputs rather than re-reading
    # each upstream audit graph again for every child receipt.
    expected={}
    for report in (package,audit,isolation,host,trace):
        for p,h in report['checked_files_sha256'].items():
            assert p not in expected or expected[p]==h,p
            expected[p]=h
    for p,h in expected.items():
        assert digest(p)==h,p
        checked[p]=h
    for p,h in native['protected_original_sha256'].items():
        assert digest(p)==h,p
        checked[p]=h
    final=Path(package['final_package'])
    assert digest(final)==package['final_package_sha256'] and final.stat().st_size==package['final_package_bytes']
    checked[str(Path(__file__).resolve())]=digest(__file__)
    result=dict(work_package='WP-1430',complete_candidate=True,hardware_acceptance_pending=True,
        current_emulator_test_performed=False,user_requested_manual_hardware_testing=True,
        verified_files=len(checked),final_package=str(final),final_package_sha256=digest(final),
        source_inputs_restored=True,epa_fix_retained=True,process_header_added=False,
        one_source_unit_changed=True,checked_files_sha256=checked)
    out=ROOT/'reports/input/wp1430-completion-v1.json'; assert not out.exists()
    out.write_bytes((json.dumps(result,indent=2)+'\n').encode())
    print('WP1430_COMPLETION_SEAL_PASS files='+str(len(checked))+' hardware_pending=1 emulator_restarted=0')

if __name__=='__main__': main()
