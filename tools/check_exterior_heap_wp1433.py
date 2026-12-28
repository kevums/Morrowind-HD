"""Validate nonallocating budget decisions against the failed door-run sample."""
import json
import subprocess
from pathlib import Path
from prepare_exterior_heap_wp1433 import ROOT, OUT as SOURCE, HEADER, digest, transform

def main():
    out = ROOT/'artifacts/diagnostics/wp1433-exterior-heap-host-v1'
    assert not out.exists(); out.mkdir()
    manifest = SOURCE/'source-manifest.json'; source = json.loads(manifest.read_bytes())
    row = source['files'][0]
    before, after = Path(row['control']).read_text(), Path(row['candidate']).read_text()
    assert transform(before) == after
    assert digest(ROOT/HEADER) == source['helper_sha256']
    assert 'if (!admitted && !distantCandidate)' in after
    assert 'heapAdmitted != 0 && activated >= heapBudget.PressureBatch' in after
    assert 'heapBudget.admit(activationMemoryFloor)' in after
    assert 'ExteriorHeapReserve' not in after
    test = ROOT/'tests/world/test_exterior_heap_budget_wp1433.cpp'
    binary = out/'budget-test'
    command = ['g++', '-std=c++20', '-O1', '-g', '-Wall', '-Wextra', '-Werror',
        '-fsanitize=address,undefined', '-fno-omit-frame-pointer', '-I'+str(ROOT), str(test), '-o', str(binary)]
    subprocess.run(command, check=True)
    run = subprocess.run([str(binary)], capture_output=True, text=True)
    log = out/'test.out'; log.write_bytes((run.stdout+run.stderr).encode())
    assert run.returncode == 0, run.stderr
    paths = [manifest, Path(row['control']), Path(row['candidate']), ROOT/HEADER, test, binary, log, Path(__file__)]
    report = dict(work_package='WP-1433', host_tests_passed=True, asan_ubsan=True,
        scene_recovery_contract_passed=True, source_transform_matches=True,
        source_manifest_sha256=digest(manifest), compile_command=command,
        repeated_visits=100, exact_failed_trace_admitted=True, probe_allocations=False,
        far_admission_unchanged=True, failed_queries_rejected=True,
        kernel_floor=4194304, credit_divisor=2, credit_maximum=4194304, pressure_batch=1,
        runtime_tested=False, checked_files_sha256={str(p):digest(p) for p in paths})
    (out/'result.json').write_bytes((json.dumps(report, indent=2)+'\n').encode())
    print('WP1433_HOST_PASS exact_failure_trace=1 repeated_visits=100 asan_ubsan=1')

if __name__ == '__main__': main()
