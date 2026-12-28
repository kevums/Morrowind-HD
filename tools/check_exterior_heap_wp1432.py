"""Check real reserve ownership, failed probes, repeat transitions and unwind."""
import json
import subprocess
from pathlib import Path
from prepare_exterior_heap_wp1432 import ROOT, OUT as SOURCE, HEADER, digest, transform

def main():
    out = ROOT/'artifacts/diagnostics/wp1432-exterior-heap-host-v1'
    assert not out.exists(); out.mkdir()
    manifest = SOURCE/'source-manifest.json'; source = json.loads(manifest.read_bytes())
    row = source['files'][0]
    before, after = Path(row['control']).read_text(), Path(row['candidate']).read_text()
    assert transform(before) == after
    assert digest(ROOT/HEADER) == source['helper_sha256']
    assert 'if (!admitted && !distantCandidate)' in after
    assert 'activated >= heapReserve.PressureBatch' in after
    test = ROOT/'tests/world/test_exterior_heap_reserve_wp1432.cpp'
    binary = out/'reserve-test'
    command = ['g++', '-std=c++20', '-O1', '-g', '-Wall', '-Wextra', '-Werror',
        '-fsanitize=address,undefined', '-fno-omit-frame-pointer', '-I'+str(ROOT), str(test), '-o', str(binary)]
    subprocess.run(command, check=True)
    result = subprocess.run([str(binary)], capture_output=True, text=True)
    log = out/'test.out'; log.write_bytes((result.stdout+result.stderr).encode())
    assert result.returncode == 0, result.stderr
    paths = [manifest, Path(row['control']), Path(row['candidate']), ROOT/HEADER, test, binary, log, Path(__file__)]
    report = dict(work_package='WP-1432', host_tests_passed=True, asan_ubsan=True,
        scene_recovery_contract_passed=True, source_transform_matches=True,
        source_manifest_sha256=digest(manifest), compile_command=command,
        repeated_batches=100, guard_held_during_batch=True, fragmented_small_blocks_reused=True,
        partial_failure_rolled_back=True, grown_heap_rejected=True, kernel_plus_held_reserve_minimum=8388608,
        far_admission_unchanged=True, failed_queries_rejected=True, exceptions_release_reserve=True,
        runtime_tested=False, checked_files_sha256={str(p):digest(p) for p in paths})
    (out/'result.json').write_bytes((json.dumps(report, indent=2)+'\n').encode())
    print('WP1432_HOST_PASS reserve_ownership=1 repeated_batches=100 asan_ubsan=1')

if __name__ == '__main__': main()
