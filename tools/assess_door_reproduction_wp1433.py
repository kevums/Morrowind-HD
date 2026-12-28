"""Record the exact WP1432 failure reproduced with the owner's second save."""
import hashlib
import json
from pathlib import Path
import re
ROOT = Path(__file__).resolve().parents[1]

def main():
    evidence = ROOT/'reports/runtime/wp1433-door-save-0001'
    result = json.loads((evidence/'wp1433-door-save-result.json').read_bytes())
    assert result['passed'] and all(result['checks'].values())
    assert result['eboot_sha256'] == '8e95f94ae9f7cdfbca456c6d354bed550258ef6761490782a254e99d02bca928'
    assert json.loads((evidence/'post-run-payload-audit.json').read_bytes())['selected_rpcs3_stopped']
    tty = (evidence/'TTY.log').read_text(errors='replace')
    rejects = re.findall(r'WP1432_HEAP_REJECT schema=1 reason=(\d+)', tty)
    assert rejects == ['6'] * 16 and 'WP1432_HEAP_ADMISSION' not in tty
    assert re.search(r'Loading cell Seyda Neen, Census and Excise Office', tty)
    assert re.search(r'Unloading cell Seyda Neen, Census and Excise Office', tty)
    summary = json.loads((evidence/'exterior-transition-summary.json').read_bytes())
    first, returned = summary['generations']
    assert first['peak_recorded_residents'] == 128
    assert returned['activated_in_recorded_batches'] == 0
    assert returned['last_residency_record']['residents'] == '9'
    assert returned['last_residency_record']['pending'] == '165'
    files = [p for p in evidence.iterdir() if p.is_file() and p.suffix in {'.json', '.txt', '.png'}]
    files.append(evidence/'TTY.log')
    report = dict(work_package='WP-1433-WP1432-REPRODUCTION', reproduced=True,
        gameplay_passed=False, fixture_restored=True, physical_ps3_evidence=False,
        eboot_sha256=result['eboot_sha256'], owner_door_save_used=True,
        ordinary_load=True, actual_office_entry_and_exit=True,
        visually_observed_empty_exterior=True, heap_growth_rejections=16,
        residents_before=128, residents_after=9, pending_after=165, activations_after=0,
        checked_files_sha256={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in files})
    out = ROOT/'reports/renderer/wp1433-wp1432-reproduction-v1.json'
    assert not out.exists()
    out.write_bytes((json.dumps(report, indent=2)+'\n').encode())
    print('WP1432_FAILURE_REPRODUCED failed_probe=HeapGrowth zero_scenery_activations=1 fixtures_restored=1')

if __name__ == '__main__': main()
