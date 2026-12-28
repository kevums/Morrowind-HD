"""Exercise pressure replacement, repeated return trips, and bounded work."""
import json
import subprocess
from pathlib import Path
from prepare_exterior_heap_wp1434 import ROOT, OUT as SOURCE, HEADER, digest, transform

def main():
    out = ROOT/'artifacts/diagnostics/wp1434-exterior-heap-host-v1'
    assert not out.exists(); out.mkdir()
    manifest = SOURCE/'source-manifest.json'; source = json.loads(manifest.read_bytes())
    row = source['files'][0]
    before, after = Path(row['control']).read_text(), Path(row['candidate']).read_text()
    assert transform(before) == after
    assert digest(ROOT/HEADER) == source['helper_sha256']
    assert '&& !stationaryNearOnly && !stationaryLocalCandidate)' in after
    assert '|| departedExteriorCellUnloaded;' in after
    assert 'heapBudget.admit(activationMemoryFloor)' in after
    assert 'Streaming::canReplace(d, candidate.distanceSquared,' in after
    assert 'Streaming::batchComplete(activated, heapAdmitted != 0, elapsed)' in after
    assert 'removeObjectFromScene(farthest->mPtr)' in after
    assert 'setPs3ExteriorReferenceResident(ptr, false);' in after
    assert 'registerReferences(insertVisitor.mDeferred, false);' in after
    assert 'ps3ExteriorActiveGridRadius = 1;' in after
    tests = ['tests/world/test_exterior_streaming_wp1434.cpp', 'tests/world/test_exterior_heap_budget_wp1433.cpp']
    paths = [manifest, Path(row['control']), Path(row['candidate']), ROOT/HEADER,
        ROOT/'platform/ps3/world/ExteriorHeapBudget.hpp', Path(__file__)]
    commands=[]
    for index, name in enumerate(tests):
        test = ROOT/name; binary = out/('test-'+str(index)); log=out/('test-'+str(index)+'.out')
        command = ['g++', '-std=c++20', '-O1', '-g', '-Wall', '-Wextra', '-Werror',
            '-fsanitize=address,undefined', '-fno-omit-frame-pointer', '-I'+str(ROOT), str(test), '-o', str(binary)]
        subprocess.run(command, check=True)
        run = subprocess.run([str(binary)], capture_output=True, text=True)
        log.write_bytes((run.stdout+run.stderr).encode()); assert run.returncode == 0, run.stderr
        commands.append(command); paths += [test,binary,log]
    report = dict(work_package='WP-1434', host_tests_passed=True, asan_ubsan=True,
        scene_recovery_contract_passed=True, source_transform_matches=True,
        source_manifest_sha256=digest(manifest), compile_commands=commands,
        return_trip_tours=20, original_heap_admission_tests_passed=True,
        admission_policy_unchanged=True, pressure_batch=4, batch_microseconds=3000,
        runtime_tested=False, checked_files_sha256={str(p):digest(p) for p in paths})
    (out/'result.json').write_bytes((json.dumps(report, indent=2)+'\n').encode())
    print('WP1434_HOST_PASS return_tours=20 original_budget_tests=1 asan_ubsan=1')

if __name__ == '__main__': main()
